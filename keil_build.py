"""核对选中目标留下的链接记录。只读取文本和 ELF 表，禁止执行工程命令。"""

from dataclasses import asdict, dataclass, field
from pathlib import Path
import os
import re
import struct


@dataclass(frozen=True)
class Execution:
    name: str
    origin: int
    used: int
    limit: int
    load: int | None
    uninit: bool
    compressed: bool


def map_regions(text: str) -> list[Execution]:
    """兼容 ARMCC 的 Base 及 Exec base/Load base 两种 MAP 格式。"""
    pattern = re.compile(
        r"(?im)^[ \t]*Execution Region\s+(\S+)\s+\((?:Exec base|Base):\s*(0x[\da-f]+),\s*"
        r"(?:Load base:\s*(0x[\da-f]+),\s*)?Size:\s*(0x[\da-f]+),\s*Max:\s*(0x[\da-f]+),([^\n]*)"
    )
    return [Execution(m[1], int(m[2], 16), int(m[4], 16), int(m[5], 16),
                      int(m[3], 16) if m[3] else None, "UNINIT" in m[6].upper(), "COMPRESSED" in m[6].upper())
            for m in pattern.finditer(text)]


def axf_segments(path: Path, entry: int, flash: int | None) -> tuple[list[tuple[int, int, int]], int]:
    """核对可执行文件、入口及 PT_LOAD。Arm 压缩镜像的运行地址以 MAP 为准。"""
    size = path.stat().st_size
    with path.open("rb") as f:
        data = f.read(52)
        if len(data) != 52 or data[:7] != b"\x7fELF\x01\x01\x01":
            return [], 0
        fields = struct.unpack("<16sHHIIIIIHHHHHH", data)
        if (fields[1:5] != (2, 40, 1, entry) or fields[9] != 32 or fields[10] > 1024
                or fields[5] + 32 * fields[10] > size):
            return [], 0
        f.seek(fields[5])
        segments = []
        executable = False
        stack = 0
        for _ in range(fields[10]):
            kind, offset, vm, _, stored, length, flags, _ = struct.unpack("<8I", f.read(32))
            if kind != 1:
                continue
            if stored > length or offset + stored > size or vm + length > 2**32:
                return [], 0
            if vm == flash and stored >= 8:
                position = f.tell()
                f.seek(offset)
                stack, reset = struct.unpack("<II", f.read(8))
                f.seek(position)
                if not reset & 1 or not vm <= (reset & ~1) < vm + stored:
                    stack = 0
            executable |= bool(flags & 1 and vm <= (entry & ~1) < vm + stored)
            segments.append((vm, stored, length))
        return (segments, stack) if executable else ([], 0)


def _path(base: Path, value: str) -> Path:
    return (base / value.strip().replace("\\", "/")).resolve()


def _text(path: Path, limit: int = 2**20) -> str:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def _option(text: str, name: str) -> str:
    values = re.findall(r'(?:^|\s)' + re.escape(name) + r'(?:=|[ \t]+)(?:"([^"\n]+)"|(\S+))', text)
    return "".join(values[0]) if len(values) == 1 else ""


@dataclass
class Build:
    scatter: Path | None = None
    stack: int = 0
    regions: list[Execution] = field(default_factory=list)
    # 只采信有同名对象、绝对地址输入段、MAP 和 AXF 佐证的未初始化对象。
    fixed: dict[str, tuple[int, int, str]] = field(default_factory=dict)
    sources: list[Path] = field(default_factory=list)
    includes: list[Path] = field(default_factory=list)
    files: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def report(self, base: Path):
        return {"files": self.files, "initial_stack": self.stack, "execution": [asdict(r) for r in self.regions],
                "extra_sources": [os.path.relpath(p, base).replace("\\", "/") for p in self.sources]}


def shared_output(project, target, targets):
    """只有同名且同目录的构建结果需要进一步区分目标。"""
    def key(item):
        common = "TargetOption/TargetCommonOption/"
        folder = _path(project.parent, item.findtext(common + "OutputDirectory") or ".")
        stem = item.findtext(common + "OutputName") or item.findtext("TargetName", "")
        return str(folder / stem.strip()).casefold()

    own = key(target)
    return any(other is not target and key(other) == own for other in targets)


def _dependencies(base, output, root, command, target, listing, active):
    """只补充当前工程真实引用但缺少头文件时可完整核对的源文件集。"""
    objects = re.findall(r'(?im)^[ \t]*"([^"\n]+\.o)"[ \t]*$', command)
    if len(objects) <= len(active) or len(objects) > 4096 or not active:
        return [], []
    listed = {str(_path(base, f.text)).casefold()
              for f in target.findall("Groups/Group/Files/File/FilePath") if f.text}
    active = {p.resolve() for p in active}
    search = set(original_includes(target, base))
    units, headers = set(), set()
    # .lnp 和 .d 可能来自不同的构建。要求 MAP 同时给出每个源文件与目标文件的对应关系。
    used = {(name.replace("\\", "/").casefold(), obj.casefold()) for name, obj in re.findall(
        r"(?im)^[ \t]*([^\n]+?\.(?:c|s|cpp|asm))\s+0x0+\s+Number\s+0\s+(\S+\.o)\s+ABSOLUTE\b", listing)}
    missing = False
    for obj in objects:
        path = _path(base, obj)
        if str(path.parent).casefold() != str(output).casefold():
            return [], []
        deps = _text(output / path.with_suffix(".d").name)
        entries = re.findall(r"(?im)^(.+?\.o):[ \t]+(.+)$", deps)
        if not entries or any(name.replace("\\", "/").lower() != obj.replace("\\", "/").lower()
                              for name, _ in entries):
            return [], []
        relative = [name.replace("\\", "/") for _, name in entries if not re.match(r"^(?:[A-Za-z]:|[/\\])", name)]
        sources = [name for name in relative if Path(name).suffix.lower() in (".c", ".s", ".cpp", ".asm")]
        if len(sources) != 1 or (sources[0].casefold(), path.name.casefold()) not in used:
            return [], []
        source = _path(base, sources[0])
        if source in units or not source.is_file() or not source.is_relative_to(root):
            return [], []
        if source not in active and (str(source).casefold() in listed or source.suffix.lower() != ".c"
                                     or path.stem.casefold() != source.stem.casefold()):
            # 绝不恢复 XML 中显式禁用的文件或分组。
            return [], []
        units.add(source)
        paths = (_path(base, name) for name in relative if name.lower().endswith(".h"))
        local = {p for p in paths if p.is_relative_to(root) and p.is_file()}
        headers.update(h for h in local if not any(h.is_relative_to(folder) for folder in search))
        if source in active and not missing:
            includes = re.findall(r'(?m)^[ \t]*#[ \t]*include[ \t]+"([^/\\"]+\.h)"', _text(source))
            missing = any(h.name in includes and not (source.parent / h.name).is_file() and
                          not any((folder / h.name).is_file() for folder in search)
                          for h in local)
    if not missing or not active < units:
        return [], []
    return sorted(units - active), sorted({p.parent for p in headers})


def original_includes(target, base):
    for item in target.findall(".//Cads/VariousControls/IncludePath"):
        for value in (item.text or "").split(";"):
            if value.strip():
                yield _path(base, value)


def read_build(project: Path, target, shared: bool, root: Path, active: list[Path],
               flash: int | None) -> Build:
    """不扫描相邻工程。共享输出时要求零错误日志明确指出所选目标。"""
    base = project.parent.resolve()
    common = target.find("TargetOption/TargetCommonOption")
    if common is None:
        return Build()
    name = target.findtext("TargetName", "").strip()
    stem = (common.findtext("OutputName") or name).strip()
    if not stem or re.search(r'[\\/:*?"<>|]', stem):
        return Build()
    out = _path(base, common.findtext("OutputDirectory") or ".")
    listing_dir = _path(base, common.findtext("ListingPath") or ".")
    if not out.is_relative_to(root) or not out.is_dir():
        return Build()
    command = _text(out / (stem + ".lnp"))
    if not command:
        return Build()
    logfile = out / (stem + ".build_log.htm")
    log = _text(logfile)
    target_ok = (re.findall(r"(?im)^\s*(?:Re)?Build target '([^'\n]+)'", log) == [name]
                 and re.search(r'(?im)[\\/" ]' + re.escape(stem) + r'\.axf"\s*-\s*0 Error\(s\)', log))
    if (shared or logfile.exists()) and not target_ok:
        return Build(notes=[f"忽略 {stem} 的旧构建记录，未确认属于目标 {name}。"])
    result = Build()
    output = _option(command, "-o")
    if not output or _path(base, output) != out / (stem + ".axf"):
        return Build(notes=[f"{stem}.lnp 输出名与目标不符，忽略旧记录。"])
    if target_ok:
        result.files.append(logfile.name)
    result.files.append(stem + ".lnp")
    scatter = _option(command, "--scatter")
    explicit = target.findtext(".//LDads/ScatterFile", "").strip()
    if (target.findtext(".//LDads/umfTarg") != "1" and explicit
            and (not scatter or _path(base, scatter) != _path(base, explicit))):
        return Build(notes=[f"{stem}.lnp 与当前链接脚本不符，忽略旧记录。"])
    if scatter:
        candidate = _path(base, scatter)
        if (candidate.is_relative_to(root) and candidate.is_file()
                and candidate.suffix.lower() in (".sct", ".scf")):
            result.scatter = candidate
            result.files.append(candidate.name)
    mapfile = _path(base, _option(command, "--list"))
    if mapfile not in {folder / (stem + ".map") for folder in (listing_dir, out)} or not mapfile.is_relative_to(root):
        return result
    listing = _text(mapfile, 32 << 20)
    entry = re.search(r"(?im)^\s*Image Entry point\s*:\s*(0x[\da-f]+)", listing)
    axf = out / (stem + ".axf")
    if not entry or not axf.is_file() or axf.is_symlink():
        return result
    segments, result.stack = axf_segments(axf, int(entry[1], 16), flash)
    if not segments or (flash is not None and not result.stack):
        result.stack = 0
        result.notes.append(f"{stem} 的 MAP、AXF 或当前 Flash 起点不一致，忽略历史地址。")
        return result
    result.regions = map_regions(listing)
    if not result.regions or (flash is not None and not any(
            r.origin == flash and r.origin <= (int(entry[1], 16) & ~1) < r.origin + r.used <= r.origin + r.limit
            for r in result.regions)):
        return Build(notes=[f"{stem}.map 的执行区与当前代码起点或 AXF 入口不符，忽略旧记录。"])
    result.files.extend([mapfile.name, axf.name])
    uninit = {(r.origin, r.used) for r in result.regions if r.uninit and r.used == r.limit}
    for m in re.finditer(r"(?im)^\s*(\w+)\s+(0x[\da-f]+)\s+Data\s+(\d+)\s+([\w.-]+)\.o"
                         r"\(\.ARM\.__AT_(0x[\da-f]+)\)", listing):
        address, size = int(m[2], 16), int(m[3])
        if (address == int(m[5], 16) and (address, size) in uninit and (address, 0, size) in segments):
            if m[1] in result.fixed:
                raise ValueError(f"MAP 含重复的绝对地址符号 {m[1]}")
            result.fixed[m[1]] = address, size, m[4]
    if target_ok and result.fixed:
        result.sources, result.includes = _dependencies(base, out, root, command, target, listing, active)
    return result
