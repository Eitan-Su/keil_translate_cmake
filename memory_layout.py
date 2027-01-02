"""静态多区布局。只翻译有确切地址、边界及初始化语义的输入段。"""

from dataclasses import dataclass, field
from pathlib import Path
import re

from keil_build import Build


@dataclass(frozen=True)
class Region:
    name: str
    origin: int
    length: int
    init: str
    inputs: tuple[str, ...]
    symbol: str = ""

    @property
    def section(self):
        return ".kf_" + self.name

    def record(self):
        return {"kind": "flash" if self.init == "flash" else "ram",
                "origin": self.origin, "length": self.length, "section": self.section,
                "init": self.init, "inputs": list(self.inputs), "symbol": self.symbol}


@dataclass
class Layout:
    flash: tuple[int, int]
    ram: tuple[int, int]
    extra: list[Region] = field(default_factory=list)
    declarations: dict[Path, dict[str, Region]] = field(default_factory=dict)

    def records(self):
        return [{"kind": kind, "origin": start, "length": length}
                for kind, (start, length) in (("flash", self.flash), ("ram", self.ram))] + [
                    r.record() for r in self.extra]

    def check(self):
        seen = {"flash", "ram"}
        selectors = set()
        for r in self.extra:
            # 在大小写无关的文件系统上，各分区的文件名也必须唯一。
            if r.name.casefold() in seen or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", r.name):
                raise ValueError(f"重复或无效的内存区名称 {r.name}")
            seen.add(r.name.casefold())
            for section in r.inputs:
                if section in selectors:
                    raise ValueError(f"多个内存区使用同一输入段 {section}")
                selectors.add(section)
        regions = sorted((r["origin"], r["length"], r.get("section", r["kind"])) for r in self.records())
        end = 0
        for origin, length, name in regions:
            if origin < 0 or length <= 0 or origin + length > 2**32:
                raise ValueError(f"内存区 {name} 超出 32 位地址空间")
            if origin < end:
                raise ValueError(f"内存区 {name} 与前一区域重叠，起点 {origin:#010x}")
            end = origin + length

    def linker_blocks(self):
        memory, sections = [], []
        for region in self.extra:
            name, section = region.name, region.section
            permissions = "rx" if region.init == "flash" else "xrw"
            memory.append(f"  {name} ({permissions}) : ORIGIN = 0x{region.origin:08X}, LENGTH = 0x{region.length:X}")
            noload = " (NOLOAD)" if region.init in ("uninit", "zero") else ""
            load = " AT > FLASH" if region.init == "copy" else ""
            sections.append(f"  {section} ORIGIN({name}){noload} : {{")
            for selector in region.inputs:
                sections.append(f"    KEEP(*({selector}))")
            sections.append(f"  }} > {name}{load}")
            if region.symbol:
                sections.append(f'  ASSERT(SIZEOF({section}) == LENGTH({name}), "Keil object size: {region.symbol}")')
            else:
                sections.append(f'  ASSERT(SIZEOF({section}) > 0, "Keil region has no input: {name}")')
            if region.init in ("copy", "zero"):
                sections.extend([
                    f"  __kf_{name}_start = ADDR({section});",
                    f"  __kf_{name}_end = ADDR({section}) + SIZEOF({section});",
                ])
                if load:
                    sections.append(f"  __kf_{name}_load = LOADADDR({section});")
        return memory, sections

    def startup(self):
        """保持原 __main 所在的初始化时机。按字节处理首尾，避免越界。"""
        lines = []
        for region in self.extra:
            if region.init not in ("copy", "zero"):
                continue
            n = region.name
            copy = region.init == "copy"
            lines += [
                f"    ldr r0, =__kf_{n}_load" if copy else "    movs r3, #0",
                f"    ldr r1, =__kf_{n}_start",
                f"    ldr r2, =__kf_{n}_end",
                f".Lkf_{n}:",
                "    cmp r1, r2",
                f"    bcs .Lkf_{n}_done",
            ]
            if copy:
                lines += ["    ldrb r3, [r0]", "    adds r0, r0, #1"]
            lines += ["    strb r3, [r1]", "    adds r1, r1, #1", f"    b .Lkf_{n}", f".Lkf_{n}_done:"]
        return lines

    def images(self):
        return [r for r in self.extra if r.init == "flash"]


def primary_address(target, kind: str):
    """关闭 Use Memory Layout from Target Dialog 时，取链接器的显式基址。"""
    ld = target.find(".//LDads")
    if (ld is None or ld.findtext("umfTarg") != "0" or ld.findtext("useFile", "0") != "0"
            or ld.findtext("ScatterFile", "").strip()):
        return None
    key = "TextAddressRange" if kind == "flash" else "DataAddressRange"
    text = ld.findtext(key, "").strip()
    if re.fullmatch(r"0[xX][\da-fA-F]{1,8}|0", text):
        return int(text, 0)
    return None


# 只匹配对象声明上的绝对地址。表达式和 sizeof 在原编译单元内交由 GCC 复核。
_AT = re.compile(
    r"\b(?P<symbol>[A-Za-z_]\w*)\s*(?:\[[^\];{}]*\]\s*)?"
    r"(?P<attribute>__attribute__\s*\(\s*\(\s*(?:"
    r"at\s*\(\s*(?P<expr>[\w \t+*/()\-]+?)\s*\)|"
    r'section\s*\(\s*"\.ARM\.__at_(?P<literal>0[xX][\da-fA-F]+)"\s*\))\s*\)\s*\))\s*;',
    re.I,
)


def _declarations(text):
    masked = re.sub(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',
                    lambda m: m[0] if m[0].lower().startswith('".arm.__at_') else " " * len(m[0]),
                    text, flags=re.S)
    return _AT.finditer(masked)


def add_fixed(layout: Layout, build: Build, sources: list[Path]):
    """历史记录只用于约束当前声明，分配大小严格限于对象本身。"""
    if not build.fixed:
        return
    owners = {v[2].casefold() for v in build.fixed.values()}
    for path in sources:
        if path.suffix.lower() != ".c" or path.stem.casefold() not in owners or not path.is_file():
            continue
        for match in _declarations(path.read_text(encoding="utf-8", errors="surrogateescape")):
            name = match["symbol"]
            if name not in build.fixed:
                continue
            origin, size, owner = build.fixed[name]
            if owner.casefold() != path.stem.casefold():
                continue
            value = match["expr"] or match["literal"]
            if re.fullmatch(r"0[xX][\da-fA-F]+", value) and int(value, 16) != origin:
                raise ValueError(f"{name} 的源码地址 {value} 与 Keil MAP 地址 {origin:#010x} 不符")
            part = Region("AT_" + name, origin, size, "uninit", (".bss.kf_" + name,), name)
            layout.extra.append(part)
            layout.declarations.setdefault(path.resolve(), {})[name] = part
    if layout.declarations:
        found = {n for entries in layout.declarations.values() for n in entries}
        if found != build.fixed.keys():
            raise ValueError("部分绝对地址对象与 Keil 记录不符，请重新构建原目标并核对固定地址")
        layout.check()


def place_fixed(source: Path, text: str, layout: Layout) -> str:
    entries = layout.declarations.get(source.resolve())
    if not entries:
        return text
    found = set()
    for match in reversed(list(_declarations(text))):
        name = match["symbol"]
        region = entries.get(name)
        if not region:
            continue
        found.add(name)
        addr = match["expr"] or match["literal"]
        replacement = (f'__attribute__((section("{region.inputs[0]}"), used));\n'
                       f"typedef char kf_check_{name}[(({addr}) == {region.origin:#x}u && "
                       f"sizeof({name}) == {region.length}u) ? 1 : -1];")
        text = text[:match.start("attribute")] + replacement + text[match.end():]
    if found != entries.keys():
        raise ValueError(f"{source.name} 中的绝对地址声明发生变化")
    return text


def _blocks(text):
    """按花括号读取加载域和执行域，换行、缩进和注释不影响层级。"""
    pos, level = 0, 0
    for match in re.finditer(r"[{}]", text):
        if match[0] == "{":
            if level == 0:
                head, body = text[pos:match.start()].split(), match.end()
            level += 1
        else:
            level -= 1
            if level < 0:
                raise ValueError("SCT 存在多余的右括号")
            if level == 0:
                if len(head) < 2:
                    raise ValueError("SCT 区域缺少地址")
                yield head, text[body:match.start()]
                pos = match.end()
    if level or text[pos:].strip():
        raise ValueError("SCT 区域不完整或含有需要预处理的表达式")


def _number(text):
    if text.startswith("(") and text.endswith(")"):
        text = text[1:-1]
    if not re.fullmatch(r"0[xX][A-Fa-f0-9]{1,8}|\d{1,10}", text):
        raise ValueError(f"SCT 需要静态地址和容量，无法解析 {text}")
    return int(text, 16 if text.lower().startswith("0x") else 10)


def _loads(text):
    text = re.sub(r"/\*.*?\*/|;[^\n]*|//[^\n]*", "", text, flags=re.S)
    return list(_blocks(text))


def _any_ram(selectors):
    body = re.sub(r"\s+", "", selectors).upper()
    return body in (".ANY(+RW).ANY(+ZI)", ".ANY(+ZI).ANY(+RW)") or bool(
        re.fullmatch(r"(?:\.ANY|\*)\((?:\+RW,?\+ZI|\+ZI,?\+RW)\)", body))


def _standard_code(selectors):
    """GNU 的向量表和通用 .text 只对应默认的 RESET、根段与只读代码规则。"""
    body = re.sub(r"\s+", "", selectors).upper()
    return bool(re.fullmatch(
        r"(?:\*(?:\.O)?\(RESET,\+FIRST\))?(?:\*\(INROOT\$\$SECTIONS\))?"
        r"(?:\.ANY|\*)\(\+RO(?:,?\+XO)?\)(?:\.ANY\(\+XO\))?", body))


def primary_regions(text):
    """没有 XML 容量时，只接受一个静态启动代码区和一个通用数据区。"""
    loads = _loads(text)
    if not loads or len(loads[0][0]) != 3:
        raise ValueError("SCT 未指定主加载区容量")
    head, body = loads[0]
    flash = tuple(map(_number, head[1:]))
    areas = list(_blocks(body))
    rw = [fields for fields, selectors in areas if _any_ram(selectors)]
    if (not areas or len(areas[0][0]) < 3 or len(rw) != 1 or len(rw[0]) != 3
            or not _standard_code(areas[0][1])):
        raise ValueError("SCT 缺少唯一的主代码区或主 RAM 区，请补充目标内存配置")
    address = areas[0][0][1]
    if address != "+0" and _number(address) != flash[0]:
        raise ValueError("SCT 的主代码运行地址与加载起点不同")
    return flash, tuple(map(_number, rw[0][1:]))


def matches_map(path, records):
    """自动生成的 SCT 可能已被另一个目标覆盖，核对每个静态执行域。"""
    for head, body in _loads(path.read_text(encoding="utf-8-sig", errors="replace")):
        for index, (fields, _) in enumerate(_blocks(body)):
            if len(fields) < 3:
                return False
            addr = head[1] if index == 0 and fields[1] == "+0" else fields[1]
            matches = [r for r in records if r.name == fields[0]]
            if (len(matches) != 1 or matches[0].origin != _number(addr) or matches[0].limit != _number(fields[-1])
                    or matches[0].uninit != ("UNINIT" in (f.upper() for f in fields[2:-1]))):
                return False
    return True


def needs_layout(path: Path, flash, ram):
    """工程已指定分区时，禁止相邻的通用 .ld 覆盖这些分区。"""
    loads = _loads(path.read_text(encoding="utf-8-sig", errors="replace"))
    if len(loads) != 1:
        return True
    head, body = loads[0]
    if tuple(map(_number, head[1:])) != flash:
        return True
    areas = list(_blocks(body))
    if len(areas) != 2 or not _standard_code(areas[0][1]) or not _any_ram(areas[1][1]):
        return True
    for (fields, _), expected in zip(areas, (flash, ram)):
        if fields[1] == "+0" and expected == flash:
            fields[1] = head[1]
        if len(fields) != 3 or tuple(map(_number, fields[1:])) != expected:
            return True
    return False


def scatter(text: str, layout: Layout):
    """识别明确分配的静态分区。额外 RAM 只有 UNINIT 才保留上电原值。"""
    loads = _loads(text)
    if not loads:
        raise ValueError("SCT 缺少加载域")
    code_seen = ram_seen = False
    names = set()
    for i, (head, body) in enumerate(loads):
        if len(head) != 3:
            raise ValueError(f"SCT 加载域 {head[0]} 需要确定的起点和长度")
        origin, limit = map(_number, head[1:])
        if not limit or origin + limit > 2**32:
            raise ValueError(f"SCT 加载域 {head[0]} 超出 32 位地址空间")
        if i == 0:
            start, size = layout.flash
            if not (start <= origin and 0 < limit <= start + size - origin):
                raise ValueError(f"SCT 加载域 {head[0]} 超出目标主 Flash")
            layout.flash = origin, limit
        children = list(_blocks(body))
        if not children:
            raise ValueError(f"SCT 加载域 {head[0]} 缺少执行域")
        for index, (fields, selectors) in enumerate(children):
            name = fields[0]
            if name in names:
                raise ValueError(f"SCT 执行域 {name} 重复")
            names.add(name)
            if fields[1] == "+0" and index == 0:
                fields[1] = head[1]
            if len(fields) < 3 or len(fields) > 4 or "{" in selectors:
                raise ValueError(f"SCT 执行域 {name} 缺少明确的静态布局")
            address, length = _number(fields[1]), _number(fields[-1])
            option = " ".join(fields[2:-1]).upper()
            if option not in ("", "UNINIT", "FIXED"):
                raise ValueError(f"SCT 执行域 {name} 的属性 {option} 需要配套链接脚本")
            if i == 0 and address == origin:
                if code_seen or option == "UNINIT" or not 0 < length <= limit:
                    raise ValueError(f"SCT 主代码区 {name} 边界错误")
                if not _standard_code(selectors):
                    raise ValueError(f"SCT 主代码区 {name} 含有专用输入段或排序规则，请提供配套 GNU 链接脚本")
                code_seen = True
                layout.flash = origin, length
                continue
            if i == 0 and (address == layout.ram[0] or _any_ram(selectors)):
                if not _any_ram(selectors):
                    raise ValueError(f"SCT 主 RAM 区 {name} 含有专用输入段，请提供配套 GNU 链接脚本")
                if (ram_seen or option or address < layout.ram[0]
                        or not 0 < length <= sum(layout.ram) - address):
                    raise ValueError(f"SCT 主 RAM 区 {name} 的初始化方式或边界需要核对")
                ram_seen = True
                layout.ram = address, length
                continue
            # 仅处理精确的输入段名。对象过滤、.ANY 跨区溢出与覆盖段不可猜测。
            pattern = re.compile(r"\*\s*\(\s*(\.?[a-zA-Z_][a-zA-Z0-9_.$-]*)\s*\)")
            inputs = tuple(pattern.findall(selectors))
            if (not inputs or pattern.sub("", selectors).strip()
                    or any(s in (".text", ".data", ".bss", ".isr_vector", ".rodata") for s in inputs)):
                raise ValueError(f"SCT 额外区域 {name} 的输入段无法唯一确定，请指定配套 GNU 链接脚本")
            if i:
                if (len(children) != 1 or address != origin or not 0 < length <= limit
                        or option == "UNINIT"):
                    raise ValueError(f"SCT 次级加载域 {head[0]} 需要同址的单一执行域")
                mode = "flash"
            elif option == "UNINIT":
                if any(s.startswith(".data.") for s in inputs):
                    raise ValueError(f"SCT 区域 {name} 将已初始化数据标记为 UNINIT")
                mode = "uninit"
            elif option == "FIXED":
                raise ValueError(f"SCT 固定执行域 {name} 需单独核对加载位置")
            elif all(s.startswith(".bss.") for s in inputs):
                mode = "zero"
            elif any(s.startswith(".bss.") for s in inputs):
                raise ValueError(f"SCT 区域 {name} 同时包含清零段和需复制的数据段，请提供配套链接脚本")
            else:
                mode = "copy"
            layout.extra.append(Region(name, address, length, mode, inputs))
    layout.check()


def reset_sequence(text: str):
    """只接受可完整重放的 ARMASM 初始化调用，在原 __main 位置初始化各数据区。"""
    body = re.search(r"(?ims)^\s*Reset_Handler\s+PROC\b(.*?)^\s*ENDP\b", re.sub(r";[^\n]*", "", text))
    if not body:
        raise ValueError("多区复制需要可核对的 Reset_Handler")
    calls, registers = [], {}
    lines = [line.strip() for line in body[1].splitlines() if line.strip()]
    for i, line in enumerate(lines):
        if re.match(r"(?:IMPORT|EXPORT)\s", line, re.I):
            continue
        load = re.fullmatch(r"LDR\s+(r[0-3])\s*,\s*=([a-z_]\w*)", line, re.I)
        if load:
            if registers:
                break
            registers[load[1].lower()] = load[2]
            continue
        branch = re.fullmatch(r"(B|BX|BL|BLX)\s+([a-z_]\w*)", line, re.I)
        if not branch:
            break
        dest = branch[2]
        if branch[1].upper().endswith("X"):
            dest = registers.get(dest.lower())
        elif registers:
            break
        if not dest or dest == "Reset_Handler":
            break
        if dest == "__main" and i == len(lines) - 1:
            return calls
        if branch[1].upper() not in ("BL", "BLX") or dest == "__main":
            break
        calls.append(f"    bl {dest}")
        registers.clear()
    raise ValueError("多区复制前的复位指令无法完整转换，请提供配套的启动文件和链接脚本")


def alternate_ram(build: Build, flash, first, second):
    """两个 .ANY 域仅有一个被使用时，要求目标、SCT、实际分配和原栈顶一致。"""
    if not build.scatter or not build.regions or not build.stack:
        raise ValueError("两个 RAM 区域需要同一目标的 SCT、MAP 和 AXF 栈顶记录")
    loads = _loads(build.scatter.read_text(encoding="utf-8-sig", errors="replace"))
    if len(loads) != 1 or tuple(map(_number, loads[0][0][1:])) != flash:
        raise ValueError("SCT 加载域与目标 Flash 分区不符")
    areas = list(_blocks(loads[0][1]))
    used = []
    if len(areas) != 3 or len(build.regions) != 3:
        raise ValueError("SCT 与 MAP 的执行区域数量不符")
    for i, ((fields, body), expected) in enumerate(zip(areas, (flash, first, second))):
        records = [r for r in build.regions if r.name == fields[0]]
        if (len(records) != 1 or tuple(map(_number, fields[1:])) != expected
                or (records[0].origin, records[0].limit) != expected or records[0].uninit
                or records[0].used > records[0].limit):
            raise ValueError(f"{fields[0]} 的目标、SCT 与 MAP 地址或容量不符")
        if not (_any_ram(body) if i else _standard_code(body)):
            raise ValueError(f"{fields[0]} 含有专用输入段，需提供板级脚本")
        if i and records[0].used:
            used.append(records[0])
    if (len(used) != 1 or used[0].origin != second[0] or not second[1]
            or not second[0] < build.stack <= second[0] + used[0].used
            or build.stack % 8 or used[0].load is None or not flash[0] <= used[0].load < sum(flash)):
        raise ValueError("无法从 MAP 和原始向量表确认所需的第二 RAM 区域")
    return second
