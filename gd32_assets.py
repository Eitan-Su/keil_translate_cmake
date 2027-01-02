"""GD32 SDK startup/linker selection for static Keil memory layouts."""

from dataclasses import dataclass
from pathlib import Path
import re
import xml.etree.ElementTree as ET


@dataclass
class Gd32Assets:
    startup: Path
    linker: Path
    content: str
    notes: list[str]


class MissingGnuPair(ValueError):
    """Neither an exact startup nor the matching script is present."""


def _check_scatter_bounds(project, target):
    """Report static conflicts before rejecting a custom GD32 reset layout."""
    from memory_layout import primary_regions

    name = target.findtext(".//LDads/ScatterFile", "").strip().replace("\\", "/")
    path = project.parent / name
    if path.suffix.lower() != ".sct" or not path.is_file():
        return
    try:
        declared = primary_regions(path.read_text(encoding="utf-8-sig", errors="replace"))
    except ValueError:
        return  # The caller still rejects non-static regions.
    conflicts = []
    for bank, (origin, size) in zip(("IROM", "IRAM"), declared):
        node = target.find(f".//OnChipMemories/{bank}")
        if node is None:
            continue
        base, limit = (_number(node.findtext(field, "0")) for field in ("StartAddress", "Size"))
        if limit and (origin < base or origin + size > base + limit):
            conflicts.append(f"{bank} 起点 {base:#010x}、长度 {limit:#x}，"
                             f"SCT 起点 {origin:#010x}、长度 {size:#x}")
    if conflicts:
        raise ValueError(f"GD32 分区超出工程主区 {path.name}。" + "。".join(conflicts)
                         + "。请核对芯片型号、外部存储配置和实际烧录范围。")


def arm_reset(device: str, project: Path, target_name: str, sources: list[Path],
              startup: Path, entries: list[str], *, layout=None, build=None) -> list[str]:
    """保留 GD32F4/H7 原有复位顺序。非默认分区还需核对器件容量或同一目标的链接记录。"""
    from devices import lookup

    families = {
        "startup_gd32f407_427": (r"GD32F(407|427)", 98),
        "startup_gd32f450_470": (r"GD32F(450|470)", 107),
        "startup_gd32h7xx": (r"GD32H75[79]", 233),
    }
    family, count = families.get(startup.stem.lower(), ("", 0))
    device = device.replace(" ", "").upper()
    if not count or not re.fullmatch(family + r"[A-Z][A-Z0-9]\w*", device):
        raise ValueError(f"GD32: matching SDK GCC startup/linker pair missing for {device}")
    target = next(t for t in ET.parse(project).findall("Targets/Target")
                  if t.findtext("TargetName") == target_name)
    if target.findtext(".//LDads/umfTarg") == "0":
        _check_scatter_bounds(project, target)
    misc = target.find(".//ArmAdsMisc")
    secondary = ["Ro1Chk", "Ro2Chk", "Ro3Chk", "Ra1Chk", "Ra2Chk", "Ra3Chk", "NoZi4", "NoZi5"]
    run_ram = (layout is not None and misc is not None and misc.findtext("StupSel") == "16"
               and misc.findtext("Ir1Chk") == "0" and misc.findtext("Ir2Chk") == "1")
    if (misc is None or target.findtext(".//LDads/useFile") != "0"
            or target.findtext(".//LDads/umfTarg") != "1"
            or not (run_ram or (misc.findtext("StupSel") == "8" and misc.findtext("Ir1Chk") == "1"
                               and misc.findtext("Ir2Chk") == "0"))
            or misc.findtext("Im1Chk") != "1"
            or any(misc.findtext(name) != "0" for name in secondary) or _fixed_sections(sources)):
        raise ValueError("GD32: 需要片内 Flash 启动与静态主区，额外分区或固定地址需单独适配")

    def memory(name):
        return tuple(_number(misc.findtext(f"OnChipMemories/{name}/{field}", "0"))
                     for field in ("StartAddress", "Size"))

    flash, ram = memory("OCR_RVCT4"), memory("OCR_RVCT9")
    h7 = device.startswith("GD32H7")
    preset = lookup(device)
    primary = {(m["kind"], m["start"], m["size"]) for m in preset.core["memory"] if m.get("default")} \
        if preset and preset.core else set()
    if (layout is not None and not h7 and ("flash", *memory("IROM")) in primary
            and ("ram", *memory("IRAM")) in primary and (flash, ram) == (layout.flash, layout.ram)):
        import memory_layout

        def fits(region, bank):
            return bank[0] <= region[0] and region[1] > 0 and sum(region) <= sum(bank)

        if run_ram:
            code = memory("OCR_RVCT5")
            if (misc.findtext("Im2Chk") != "0" or not fits(code, memory("IRAM"))
                    or not fits(ram, memory("IRAM"))):
                raise ValueError("GD32: SRAM 执行地址超出片内 RAM")
            layout.flash = code
        elif not fits(flash, memory("IROM")) or ram != memory("IRAM"):
            raise ValueError("GD32: 分区与器件默认主区不同，请指定配套的启动和链接文件")
        elif misc.findtext("Im2Chk") != "0":
            if misc.findtext("Im2Chk") != "1" or build is None:
                raise ValueError("GD32: 缺少第二数据区的分配依据")
            layout.ram = memory_layout.alternate_ram(build, flash, ram, memory("OCR_RVCT10"))
        layout.check()
    elif (run_ram or ("flash", *flash) not in primary or ("ram", *ram) not in primary
            or flash != memory("IROM") or ram != memory("IRAM") or flash[0] != 0x08000000
            or ram[0] != (0x24000000 if h7 else 0x20000000) or not flash[1] or ram[1] < 0x8000
            or (misc.findtext("Im2Chk") != "0" and not
                (h7 and misc.findtext("Im2Chk") == "1" and memory("OCR_RVCT10") == (0, 0x10000)))):
        raise ValueError("GD32: 分区与器件默认主区不同，请指定配套的启动和链接文件")

    text = re.sub(r";[^\n]*", "", startup.read_text(encoding="utf-8", errors="ignore"))
    vectors = re.search(r"(?ms)^__Vectors\b(.*?)^__Vectors_End\b", text)
    body = re.search(r"(?ms)^Reset_Handler\s+PROC\b(.*?)^\s*ENDP\b", text)
    if (not vectors or len(entries) != count or entries[:2] != ["__initial_sp", "Reset_Handler"]
            or not re.fullmatch(r"(\s*DCD\s+\w+){%d}\s*" % count, vectors[1])):
        raise ValueError("GD32: 请核对 ARM 启动代码的完整中断向量表")
    ops = [re.sub(r"\s+", "", ln) for ln in body[1].splitlines()
           if ln.strip() and not ln.strip().startswith(("IMPORT ", "EXPORT "))] if body else []
    main = ["LDRR0,=__main", "BXR0"]
    init = ["LDRR0,=SystemInit", "BLXR0"]
    if h7 and ops == [
            "LDRR0,=|Image$$RW_IRAM1$$RW$$Base|", "ADDR1,R0,#0x8000", "LDRR2,=0x0",
            "MEM_INITSTRDR2,R2,[R0],#8", "CMPR0,R1", "BNEMEM_INIT", *init, *main]:
        return [
            "    ldr r0, =_sstack", "    add r1, r0, #0x8000", "    movs r2, #0",
            ".Linit_ram:", "    strd r2, r2, [r0], #8", "    cmp r0, r1", "    bne .Linit_ram",
            "    bl SystemInit",
        ]
    if not h7 and ops == init + main:
        return ["    bl SystemInit"]
    if not h7 and ops == main:
        return []
    raise ValueError("GD32: 复位流程含未识别的初始化代码")


def _without_comments(text: str) -> str:
    return re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.S)


def _number(value: str) -> int:
    match = re.fullmatch(r"(0x[0-9a-f]+|[0-9]+)([km]?)", value.strip(), re.I)
    if not match:
        raise ValueError(f"GD32: unsupported memory expression: {value}")
    return int(match[1], 16 if match[1].lower().startswith("0x") else 10) * {
        "": 1, "k": 1024, "m": 1024 * 1024,
    }[match[2].lower()]


def _fixed_sections(sources: list[Path]) -> dict[str, int]:
    sections: dict[str, int] = {}
    attribute = re.compile(
        r'\b(?P<symbol>[A-Za-z_]\w*)\s*(?:\[[^\]\n]*\]\s*)?'
        r'__attribute__\s*\(\(\s*(?:at\s*\(\s*(?P<address>0x[0-9a-fA-F]+)\s*\)'
        r'|section\s*\(\s*"(?P<section>\.[\w.]+)"\s*\))'
    )
    for source in sources:
        if source.suffix.lower() not in {".c", ".cpp", ".cc", ".cxx"}:
            continue
        text = source.read_text(encoding="utf-8", errors="ignore")
        if "__attribute__" not in text or not re.search(r"\bat\s*\(", text):
            continue
        symbols: dict[str, dict[str, set]] = {}
        for match in attribute.finditer(_without_comments(text)):
            values = symbols.setdefault(match["symbol"], {"address": set(), "section": set()})
            for key in values:
                if match[key]:
                    values[key].add(match[key])
        for symbol, values in symbols.items():
            if not values["address"]:
                continue
            if len(values["address"]) != 1 or len(values["section"]) != 1:
                raise ValueError(f"GD32: ambiguous fixed-address declaration: {source}: {symbol}")
            section = next(iter(values["section"]))
            address = int(next(iter(values["address"])), 16)
            if section in sections and sections[section] != address:
                raise ValueError(f"GD32: conflicting fixed addresses for {section}")
            sections[section] = address
    return sections


def select_assets(
    device: str, project: Path, target_name: str, sources: list[Path],
    original_startup: Path, arm_vectors: list[str], stack_heap: tuple[int, int],
) -> Gd32Assets:
    match = re.fullmatch(r"(GD32[A-Z]\d{3})[A-Z]([0-9A-Z])[A-Z0-9_-]*", device.replace(" ", ""), re.I)
    if not match:
        raise ValueError(f"GD32: unsupported device identifier: {device}")
    expected = f"{match[1].lower()}x{match[2].upper()}_flash.ld"
    gcc_dir = (original_startup.parent if original_startup.parent.name.lower() == "gcc"
               else original_startup.parent.parent / "GCC")
    startup = gcc_dir / (original_startup.stem + ".S")
    sdk_linker = gcc_dir / "Ld" / expected
    if not startup.exists() and not sdk_linker.exists():
        raise MissingGnuPair(f"GD32: matching SDK GCC startup/linker pair missing: {startup}, {sdk_linker}")
    if not startup.is_file() or not sdk_linker.is_file():
        raise ValueError(f"GD32: matching SDK GCC startup/linker pair missing: {startup}, {sdk_linker}")
    startup_text = _without_comments(startup.read_text(encoding="utf-8"))
    vectors = re.search(r"__gVectors:\s*(.*?)\.size\s+__gVectors", startup_text, re.S)
    entries = re.findall(r"\.word\s+([A-Za-z_]\w*|0)\b", vectors[1]) if vectors else []
    if not arm_vectors and original_startup.resolve() == startup.resolve():
        arm_vectors = entries
    if len(arm_vectors) < 2 or entries[1:] != arm_vectors[1:]:
        raise ValueError(f"GD32: GCC and Keil interrupt vectors differ: {startup}")
    if not re.search(r"\.section\s+\.vectors\b", startup_text):
        raise ValueError(f"GD32: unsupported GCC vector section: {startup}")

    tree = ET.parse(project)
    target = next(t for t in tree.findall(".//Targets/Target") if t.findtext("TargetName") == target_name)
    if target.findtext(".//LDads/useFile") == "1" or (target.findtext(".//LDads/umfTarg") == "0"
                                                       and target.findtext(".//LDads/ScatterFile", "").strip()):
        _check_scatter_bounds(project, target)
        raise ValueError("GD32: custom scatter layout requires explicit conversion")
    memories = target.find(".//OnChipMemories")
    if memories is None:
        raise ValueError("GD32: target memory configuration is missing")
    for flag in ("hadIROM2", "hadIRAM2"):
        if target.findtext(f".//ArmAdsMisc/{flag}") == "1":
            raise ValueError("GD32: multiple memory regions require explicit conversion")
    layout = {}
    for name, nodes in (("FLASH", ("OCR_RVCT4", "IROM")), ("RAM", ("OCR_RVCT9", "IRAM"))):
        for node_name in nodes:
            node = memories.find(node_name)
            if node is not None:
                origin = _number(node.findtext("StartAddress", "0"))
                size = _number(node.findtext("Size", "0"))
                if size:
                    layout[name] = (origin, size)
                    break
        if name not in layout:
            raise ValueError(f"GD32: {name} configuration is missing")

    # 仅检查工程实际引用的源码目录，避免选中相邻例程的专用分区。
    local = {p.parent / expected for p in sources if p.suffix.lower() in {".c", ".cpp", ".cc", ".cxx"}}
    local = {p.resolve() for p in local if p.is_file()}
    if len(local) > 1:
        raise ValueError(f"GD32: ambiguous project linker scripts: {sorted(local)}")
    linker = next(iter(local)) if local else sdk_linker
    content = linker.read_text(encoding="utf-8")
    clean = _without_comments(content)
    for symbol in ("__gVectors", "_sp", "_sidata", "_sdata", "_edata", "_sbss", "_ebss"):
        pattern = rf"\b{symbol}\b" if symbol == "__gVectors" else rf"\b{symbol}\s*="
        if not re.search(pattern, clean):
            raise ValueError(f"GD32: linker contract is missing {symbol}: {linker}")
    if not re.search(r"KEEP\s*\(\s*\*\(\s*\.vectors\s*\)\s*\)", clean):
        raise ValueError(f"GD32: linker does not retain the GCC vector table: {linker}")
    memory_pattern = re.compile(
        r"(?m)^(\s*(FLASH|RAM)\s*\([^)]*\)\s*:\s*ORIGIN\s*=\s*)"
        r"([^,\n]+)(,\s*LENGTH\s*=\s*)([^\n}]+)"
    )
    regions = list(memory_pattern.finditer(clean))
    if sorted(m[2] for m in regions) != ["FLASH", "RAM"]:
        raise ValueError(f"GD32: unsupported linker memory layout: {linker}")
    notes = []
    for region in regions:
        configured = layout[region[2]]
        if configured != (_number(region[3]), _number(region[5])):
            notes.append(f"GD32 {region[2]} uses Keil target configuration: 0x{configured[0]:08X}+0x{configured[1]:X}")
    content = memory_pattern.sub(
        lambda m: f"{m[1]}0x{layout[m[2]][0]:08X}{m[4]}0x{layout[m[2]][1]:X}", content,
    )
    for symbol, size in zip(("__stack_size", "__heap_size"), stack_heap):
        content, count = re.subn(
            rf"(?m)^\s*{symbol}\s*=\s*[^;]+;", f"  {symbol} = 0x{size:X};", content,
        )
        if count != 1:
            raise ValueError(f"GD32: unsupported {symbol} reservation: {linker}")

    for section, address in _fixed_sections(sources).items():
        origin, length = layout["FLASH"]
        if not origin < address < origin + length:
            raise ValueError(f"GD32: fixed section {section} is outside target FLASH")
        section_match = re.search(rf"(?m)^\s*{re.escape(section)}\s+(0x[0-9a-fA-F]+)\s*:", clean)
        if section_match:
            if int(section_match[1], 16) != address:
                raise ValueError(f"GD32: fixed section address mismatch: {section}")
        else:
            block = f"  {section} 0x{address:08X} : {{ KEEP(*({section})) }} > FLASH\n"
            content, count = re.subn(r"(?m)^(\s*\.text\s*:)", lambda m: block + m[1], content, count=1)
            if count != 1:
                raise ValueError("GD32: cannot place the fixed section before .text")
        content += f'\nASSERT(ADDR({section}) == 0x{address:08X}, "GD32 fixed section address mismatch")\n'
    content += (
        '\nASSERT(ADDR(.vectors) == ORIGIN(FLASH), "GD32 vector address mismatch")\n'
        'ASSERT(_sp <= ORIGIN(RAM) + LENGTH(RAM), "GD32 stack exceeds RAM")\n'
        'PROVIDE(__HeapBase = end);\nPROVIDE(__HeapLimit = _heap_end);\n'
    )
    return Gd32Assets(startup, linker, content, notes)
