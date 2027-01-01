"""Keep the Nuvoton BSP's startup and scatter settings paired with its GNU assets."""
from hashlib import sha256
from pathlib import Path
import re


# OpenNuvoton/M55M1BSP 066a66f97d5e. M55M1.scf contains conditionals,
# arithmetic and a separate stack in DTCM. Only this reviewed non-CMSE pair
# can supply extra regions absent from the Keil memory editor.
M55_MAIN = ((0x00100000, 0x200000), (0x20100000, 0x150000))
M55_EXTRA = (("itcm", 0x00000000, 0x10000), ("ram", 0x20000000, 0x20000),
             ("ram", 0x20310000, 0x2000))


def m55m1_linker(scatter: Path, flash: tuple, ram: tuple) -> Path:
    linker = scatter.parent.parent / "GCC/M55M1.ld"
    if scatter.name != "M55M1.scf" or scatter.parent.name != "ARM" or (flash, ram) != M55_MAIN:
        raise ValueError("M55M1 工程主区与 BSP 分区有差异，请指定配套的 GNU 链接脚本")
    for path, digest in (
        (scatter, "c4795befa8ebbceedf6a21b06e6a298c54827f3421cfa620c119f6efdc676071"),
        (linker, "91b7779244ac4753606fe53b941eedb49da7099e00a05ff9946586580e7a9c98"),
    ):
        # Accept CRLF checkouts. An edited or missing pair must not enable TCM.
        if (not path.is_file() or path.stat().st_size > 128 * 1024
                or sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != digest):
            raise ValueError(f"M55M1 请核对 {path.name} 的 TCM、栈和 TrustZone 分区")
    return linker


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
