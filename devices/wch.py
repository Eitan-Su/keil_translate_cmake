"""Match the active WCH startup vector table to the SDK's conditional IRQ declarations."""

from pathlib import Path
import re


def lcd_header(source):
    """Keep the volatile storage qualifier used by the WCH TFT driver."""
    from legacy_compat import fingerprint

    header = source.with_name("lcd.h")
    driver = source.with_name("lcd.c")
    if (not header.is_file() or not driver.is_file()
            or fingerprint(header, driver) != "320f5acd397f9a8e2b62a1c329e0e5e71a91fc133f062338b8c30dc55b2871e1"):
        return None
    return re.sub(rb"extern u16 ((?:POINT|BACK)_COLOR);", rb"extern vu16 \1;", header.read_bytes())


def startup_variant(device, sources, includes, explicit):
    variants = ("D6", "D8", "D8C", "D8W")
    names = {"CH32F20x_" + part for part in variants}
    if explicit & names:
        return None, ""
    choices = {m[1].upper() for path in map(Path, sources)
               if (m := re.fullmatch(r"startup_ch32f20x_(D6|D8[CW]?)\.s", path.name, re.I)) and path.is_file()}
    if len(choices) != 1:
        return None, ""
    header = next((Path(d) / "ch32f20x.h" for d in includes if (Path(d) / "ch32f20x.h").is_file()), None)
    if not header:
        return None, ""
    # Only the multi-variant SDK guards its default selection this way.
    guard = "&&".join(f"!defined(CH32F20x_{part})" for part in variants)
    text = header.read_text(encoding="utf-8", errors="ignore")
    if not any(re.sub(r"\s+", "", line) == "#if" + guard for line in text.splitlines()):
        return None, ""
    part = choices.pop()
    macro = "CH32F20x_" + part
    note = f"依据原工程启动向量和 ch32f20x.h 选择 {macro}。"
    models = {"D6": r"203(?:K8|C[68])", "D8": r"203(?:CB|R[BC]|VC)",
              "D8C": r"20[57]\w+", "D8W": r"208\w+"}
    if not re.fullmatch("CH32F" + models[part], device, re.I):
        note += f"启动向量与器件 {device} 的默认系列不同，保留原器件和容量，烧录前请核对型号和外设。"
    return macro, note
