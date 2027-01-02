"""由 Keil 目标及配套 STM32 器件资料共同确认的 SRAM 布局。"""

from pathlib import Path
import re


def contiguous_sram(target, preset):
    """Keil 可将同一片连续 SRAM 列为 IRAM1 和 IRAM2。保留未选用的分区。"""
    if not preset or not preset.model.upper().startswith("STM32F4"):
        return None
    options = target.find(".//ArmAdsMisc")
    if options is None or target.findtext(".//LDads/ScatterFile", "").strip():
        return None
    if any(options.findtext(key) != "1" for key in ("Im1Chk", "Im2Chk", "hadIRAM2")):
        return None
    if any(options.findtext(key, "0") != "0" for key in ("NoZi4", "NoZi5")):
        return None
    banks = []
    for key in ("OCR_RVCT9", "OCR_RVCT10"):
        path = "OnChipMemories/" + key + "/"
        try:
            banks.append(tuple(int(options.findtext(path + name, ""), 0) for name in ("StartAddress", "Size")))
        except ValueError:
            return None
    (start, size), (next_start, extra) = banks
    ram = preset.region("ram")
    if (ram and size > 0 and extra > 0 and start + size == next_start
            and start == ram["start"] and size + extra == ram["size"]):
        return start, size + extra
    return None


# STM32CubeH7 的 Ethernet 接口为 ARMCC 标出绝对地址，为 GCC 标出输入段名。
# 只有两组声明均存在，且芯片 D2 SRAM 覆盖整个区域时，才生成对应的 NOLOAD 段。
ETHERNET = (
    ("DMARxDscrTab", ".RxDecripSection", 0x30040000),
    ("DMATxDscrTab", ".TxDecripSection", 0x30040100),
    ("memp_memory_RX_POOL_base", ".Rx_PoolSection", 0x30040200),
)


def ethernet_dma(preset, sources, *, generating=False):
    if not preset or not preset.core or preset.layout or not preset.model.upper().startswith("STM32H7"):
        return None
    base, end = 0x30040000, 0x30048000
    drivers = {Path(p) for p in sources if Path(p).name.lower() == "ethernetif.c"}
    declarations = []
    for driver in drivers:
        if driver.is_file():
            text = driver.read_text(encoding="utf-8", errors="replace")
            declarations.append(re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.S))
    if not any(section in text for _, section, _ in ETHERNET for text in declarations):
        return None

    def unresolved():
        # 仅在自动生成链接脚本时拒绝孤立段，工程自带的 GNU 脚本可采用自定义分区。
        if generating:
            raise ValueError("无法确定 STM32H7 以太网 DMA 地址，请核对 ethernetif.c 和 D2 SRAM，或指定配套链接脚本")
        return None

    if (len(drivers) != 1 or not any(m["kind"] == "ram" and m["start"] <= base and m["start"] + m["size"] == end
                                     for m in preset.core["memory"])):
        return unresolved()
    lines = declarations[0].splitlines()
    for symbol, section, address in ETHERNET:
        attrs = [line for line in lines if "__attribute__" in line and re.search(rf"\b{symbol}\b", line)]
        addresses = [int(v, 16) for line in attrs for v in re.findall(r"\bat\s*\(\s*(0x[\da-f]+)\s*\)", line, re.I)]
        sections = [v for line in attrs for v in re.findall(r'\bsection\s*\(\s*"([^"]+)"\s*\)', line)]
        if addresses != [address] or sections != [section] or any("=" in line for line in attrs):
            return unresolved()
    return {"kind": "reserved", "section": ".ethernet_dma", "origin": base, "length": end - base,
            "symbols": {name: addr for name, _, addr in ETHERNET}}


def ethernet_sections(region):
    lines = ["  .ethernet_dma (NOLOAD) :", "  {"]
    for _, section, address in ETHERNET:
        lines.extend([f"    . = 0x{address - region['origin']:X};", f"    KEEP(*({section}))"])
    lines.append("  } > ETH_DMA")
    for name, _, address in ETHERNET:
        lines.append(f'  ASSERT({name} == 0x{address:X}, "STM32H7: incorrect {name} address")')
    return lines
