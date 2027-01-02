"""Keep the Nuvoton BSP's startup and scatter settings paired with its GNU assets."""
from hashlib import sha256
from pathlib import Path
import re
from typing import NamedTuple


# OpenNuvoton/M55M1BSP 066a66f97d5e. M55M1.scf contains conditionals,
# arithmetic and a separate stack in DTCM. Only reviewed non-CMSE pairs
# can supply extra regions absent from the Keil memory editor.
M55_MAIN = ((0x00100000, 0x200000), (0x20100000, 0x150000))
M55_EXTRA = (("itcm", 0x00000000, 0x10000), ("ram", 0x20000000, 0x20000),
             ("ram", 0x20310000, 0x2000))


# The FreeRTOS projects use their own Flash vectors and reserve an 8 KiB
# stack and a 16 KiB heap in DTCM. Do not substitute the common BSP script.
M55_BSP_SCF = "c4795befa8ebbceedf6a21b06e6a298c54827f3421cfa620c119f6efdc676071"
M55_BSP_GNU = "91b7779244ac4753606fe53b941eedb49da7099e00a05ff9946586580e7a9c98"
M55_PAIRS = {
    ("ARM", M55_BSP_SCF): M55_BSP_GNU,
    ("Keil", "98d76ad8b5bd5f28500cd5c0b5a950df7d96e5913b61be6a8ce555e41f66c194"):
        "e19f8da925008db053af9316eda7301869d1a89dfd19cd6f8259e1154f5fb2ee",
    ("Keil", "ee8e412005ac426fd5ea258a96e0b650771626f16f2e9acec15e1730540bf890"):
        "3c7c4fc1abd75c9876832c7529c60abc12e5414377c929fef6a6790dad3e461d",
}


def _inactive_editor(target, flash, ram):
    """SDH_FATFS retains stale editor addresses while explicitly using the BSP scatter."""
    if (target is None or target.findtext(".//LDads/umfTarg") != "0"
            or (flash, ram) != ((0x10000000, 0x200000), (0x30000000, 0x20000))):
        return False
    for name, region in zip(("IROM", "IRAM"), M55_MAIN):
        node = target.find(".//OnChipMemories/" + name)
        if node is None or tuple(int(node.findtext(k) or "0", 0) for k in ("StartAddress", "Size")) != region:
            return False
    return True


class M55Layout(NamedTuple):
    linker: Path
    flash_vectors: bool = False
    stack: int = 0
    heap: int = 0

    def render(self):
        # The base script has been checked before these two symbol assignments.
        return (f"STACK_SIZE = {self.stack:#x};\nHEAP_SIZE = {self.heap:#x};\n"
                + self.linker.read_text(encoding="utf-8"))


def _read_script(path):
    if not path.is_file() or path.stat().st_size > 128 * 1024:
        raise ValueError(f"M55M1 请核对 {path.name} 的 TCM、栈和 TrustZone 分区")
    return path.read_bytes().replace(b"\r\n", b"\n")


def _bsp_sizes(text):
    """Only allow literal changes to the BSP's two size definitions."""
    sizes = []
    for name in ("STACK_SIZE", "HEAP_SIZE"):
        pattern = rf"(?m)^(?P<guard>#ifndef {name}\n)?#define {name}[ \t]+(0x[\da-fA-F]+)(?(guard)\n#endif)$"
        matches = re.findall(pattern, text)
        if len(matches) != 1:
            return None
        size = int(matches[0][1], 16)
        if not size or size % 8 or size > (0x20000 if name == "STACK_SIZE" else 0x130000):
            raise ValueError(f"M55M1 请核对 {name} 的容量和八字节对齐")
        sizes.append(size)
        canonical = f"#ifndef {name}\n#define {name:<16}0x00000800\n#endif"
        if name == "STACK_SIZE" and not matches[0][0]:
            canonical += "\n"
        text = re.sub(pattern, canonical, text)
    if sha256(text.encode()).hexdigest() == M55_BSP_SCF:
        return tuple(sizes)
    return None


def _check_isp_region(scf, linker):
    """Point out an incompatible updater pair without substituting a Flash size."""
    start = re.findall(rb"(?m)^#define[ \t]+APROM_ISP_START[ \t]+(0x[\da-fA-F]+)[ \t]*$", scf)
    size = re.findall(rb"(?m)^#define[ \t]+APROM_ISP_SIZE[ \t]+(0x[\da-fA-F]+)[ \t]*$", scf)
    if len(start) != 1 or len(size) != 1 or not linker.is_file():
        return
    regions = re.findall(rb"(?m)^[ \t]*FLASH\s*\([rwx]+\)\s*:\s*ORIGIN\s*=\s*(0x[\da-fA-F]+)"
                         rb"\s*,\s*LENGTH\s*=\s*(0x[\da-fA-F]+)[ \t]*$", _read_script(linker))
    if len(regions) == 1:
        isp = int(start[0], 16), int(size[0], 16)
        flash = tuple(int(value, 16) for value in regions[0])
        if isp != flash:
            raise ValueError(f"M55M1 分区冲突。SCF 中 APROM_ISP 起点 {isp[0]:#010x}、长度 {isp[1]:#x}，"
                             f"GNU FLASH 起点 {flash[0]:#010x}、长度 {flash[1]:#x}。"
                             "请核对升级分区、LDROM 向量和加载规则。")


def m55m1_layout(scatter: Path, flash: tuple, ram: tuple, target=None):
    if scatter.suffix.lower() != ".scf" or ((flash, ram) != M55_MAIN and not _inactive_editor(target, flash, ram)):
        raise ValueError("M55M1 工程主区与 BSP 分区有差异，请指定配套的 GNU 链接脚本")
    data = _read_script(scatter)
    linker = scatter.parent.parent / "GCC" / (scatter.stem + ".ld")
    expected = M55_PAIRS.get((scatter.parent.name, sha256(data).hexdigest()))
    if expected and scatter.name == "M55M1.scf":
        if sha256(_read_script(linker)).hexdigest() == expected:
            return M55Layout(linker, scatter.parent.name == "Keil")
    elif target is not None and scatter.parent.name == "Keil":
        _check_isp_region(data, linker)
        # The project-local GCC file may be stale. Match the common template
        # beside the selected startup, preserving the sizes in the Keil file.
        sizes = _bsp_sizes(data.decode("utf-8", errors="replace"))
        if not sizes:
            raise ValueError("M55M1 请核对 SCF 与 GNU 脚本的 TCM、栈和 TrustZone 分区")
        sources = {scatter.parent / node.findtext("FilePath", "").replace("\\", "/")
                   for group in target.findall("Groups/Group")
                   if group.findtext("GroupOption/CommonProperty/IncludeInBuild") != "0"
                   for node in group.findall("Files/File")
                   if node.findtext("FileOption/CommonProperty/IncludeInBuild") != "0"}
        starts = [p.resolve() for p in sources if p.name == "startup_M55M1.c" and p.is_file()]
        if len(starts) == 1:
            base = starts[0].parent / "GCC/M55M1.ld"
            if sha256(_read_script(base)).hexdigest() == M55_BSP_GNU:
                return M55Layout(base, False, *sizes)
    raise ValueError("M55M1 请核对 SCF 与 GNU 脚本的 TCM、栈和 TrustZone 分区")


def m55m1_linker(scatter: Path, flash: tuple, ram: tuple) -> Path:
    return m55m1_layout(scatter, flash, ram).linker


def _vectors(text):
    body = text.split("__Vectors:", 1)[-1].split("Reset_Handler:", 1)[0]
    entries = re.findall(r"(?m)^\s*\.(?:word|long)\s+(\w+)\s*$", re.sub(r"//[^\n]*|/\*.*?\*/", "", body, flags=re.S))
    if len(entries) != 118 or entries[1] != "Reset_Handler" or text.count("__Vectors:") != 1:
        raise ValueError("M2351 启动文件的中断向量表需要核对")
    return entries


def m2351_startup(arm, gnu):
    """Retain all vector indices and ARM stack/heap reservations."""
    names = {"__initial_sp": "__StackTop", "DEFAULT_IRQHandler": "Default_Handler"}
    if [names.get(v, v) for v in _vectors(arm)] != _vectors(gnu):
        raise ValueError("M2351 的 ARM 与 GCC 中断向量表有差异")
    if not re.search(r"Reset_Handler:\s+LDR\s+R0,\s*=SystemInit\s+BLX\s+R0\s+LDR\s+R0,\s*=__main\s+BX\s+R0\s+//", arm):
        raise ValueError("M2351 请核对工程自定义的复位处理程序")
    for name in ("Stack_Size", "Heap_Size"):
        pattern = rf"(?m)^([ \t]*\.equ\s+{name},\s*)(0x[\da-fA-F]+)[ \t]*$"
        matches = re.findall(pattern, arm)
        if len(matches) != 1 or int(matches[0][1], 16) % 8 or (name == "Stack_Size" and not int(matches[0][1], 16)):
            raise ValueError(f"M2351 请核对工程中的 {name}")
        gnu, count = re.subn(pattern, rf"\g<1>{matches[0][1]}", gnu)
        if count != 1:
            raise ValueError(f"M2351 GCC 启动文件缺少唯一的 {name}")
    return gnu


def m2351_linker(text, flash, ram):
    """Narrow the BSP's two physical banks to the target's primary partition."""
    pattern = (r"(?ms)^MEMORY\s*\{\s*FLASH\s*\(rx\)\s*:\s*ORIGIN\s*=\s*0x0+,\s*LENGTH\s*=\s*0x80000\s*"
               r"(?:/\*[^*]*\*/\s*)?RAM\s*\(rwx\)\s*:\s*ORIGIN\s*=\s*0x20000000,\s*LENGTH\s*=\s*0x18000\s*"
               r"(?:/\*[^*]*\*/\s*)?\}")
    for (start, length), base, maximum in ((flash, 0, 0x80000), (ram, 0x20000000, 0x18000)):
        if start != base or not length or not 0 < length <= maximum or length % 8:
            raise ValueError("M2351 需要与 BSP 相符的 IROM 和 IRAM 主区")
    replacement = ("MEMORY\n{\n"
                   f"  FLASH (rx) : ORIGIN = 0x{flash[0]:08X}, LENGTH = 0x{flash[1]:X}\n"
                   f"  RAM (rwx)  : ORIGIN = 0x{ram[0]:08X}, LENGTH = 0x{ram[1]:X}\n}}")
    text, count = re.subn(pattern, replacement, text)
    if (count != 1 or "ENTRY(Reset_Handler)" not in text or "ASSERT(__StackLimit >= __HeapLimit" not in text
            or re.search(r"(?m)^\s*INCLUDE\b", text)):
        raise ValueError("M2351 需要配套的 GCC Flash 链接脚本")
    return text
