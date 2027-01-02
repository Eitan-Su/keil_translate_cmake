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


def fixed_pools(preset, sources, armcc5, *, generating=False):
    """ALIENTEK F407 allocator. AC5 puts each table immediately after its pool.

    Only reserve the declared arrays, never the whole external FSMC address space.
    The board code configures SRAM and initializes the allocation tables after reset.
    """
    if not preset or not preset.core or not preset.model.upper().startswith("STM32F407"):
        return []

    def text(path):
        if not path or not path.is_file():
            return ""
        return re.sub(r"/\*.*?\*/|//[^\n]*", "", path.read_text(encoding="utf-8", errors="ignore"), flags=re.S)

    def unique(name):
        paths = {Path(p) for p in sources if Path(p).name.lower() == name}
        return paths.pop() if len(paths) == 1 else None

    def unresolved():
        if generating:
            raise ValueError("无法核对 CCM 和 FSMC 外部内存池的声明、片选或初始化，请提供板级链接脚本")
        return []

    allocator = unique("malloc.c")
    declarations = re.sub(r"\s+", "", text(allocator))
    if "mem3mapbase" not in declarations or "at(0x68000000)" not in declarations:
        return []
    sram = unique("sram.c")
    main = re.sub(r"\s+", "", text(unique("main.c")))
    if (not armcc5 or not sram or "#if!(__ARMCC_VERSION>=6010050)" not in declarations
            or "SRAM_FSMC_NEX == 3" not in text(sram)
            or not re.search(r"(?m)^\s*#define\s+SRAM_FSMC_NEX\s+3\s*$", text(sram.with_suffix(".h")))
            or not re.search(r"sram_init\(\);.*?my_mem_init\(SRAMEX\);.*?my_mem_init\(SRAMCCM\);", main)
            or not any(m["kind"] == "ram" and m["start"] == 0x10000000 and m["size"] == 65536
                       for m in preset.core["memory"])):
        return unresolved()
    ac5 = declarations.split("#if!(__ARMCC_VERSION>=6010050)", 1)[1].split("#else", 1)[0]
    definitions = text(allocator.with_suffix(".h"))

    def macro(name):
        values = re.findall(rf"(?m)^[ \t]*#define[ \t]+{name}[ \t]+([^\n]+)$", definitions)
        return re.sub(r"\s+", "", values[0]) if len(values) == 1 else ""

    if macro("MT_TYPE") != "uint16_t":
        return unresolved()
    result = []
    for i, section, origin, limit in ((2, ".ccm_pool", 0x10000000, 65536),
                                      (3, ".fsmc_pool", 0x68000000, 1024 * 1024)):
        base, table = f"mem{i}base", f"mem{i}mapbase"
        size, entries, block = f"MEM{i}_MAX_SIZE", f"MEM{i}_ALLOC_TABLE_SIZE", f"MEM{i}_BLOCK_SIZE"
        match = re.fullmatch(r"([1-9]\d{0,2})\*1024", macro(size))
        if (not match or macro(block) != "32" or macro(entries) != f"{size}/{block}"
                or f"static__align(64)uint8_t{base}[{size}]__attribute__((at({origin:#x})));" not in ac5
                or f"staticMT_TYPE{table}[{entries}]__attribute__((at({origin:#x}+{size})));" not in ac5):
            return unresolved()
        pool = int(match[1]) * 1024
        length = pool + 2 * (pool // 32)
        if length > limit:
            return unresolved()
        result.append({"kind": "reserved", "section": section, "origin": origin, "length": length,
                       "symbols": {base: origin, table: origin + pool}})
    return result


def pool_sections(pools):
    memory, sections = [], []
    for region in pools:
        section = region["section"]
        name = section[1:].upper()
        memory.append(f"  {name} (rw) : ORIGIN = {region['origin']:#x}, LENGTH = {region['length']:#x}")
        sections.append(f"  {section} (NOLOAD) : {{")
        for symbol, address in region["symbols"].items():
            sections.append(f"    . = {address - region['origin']:#x}; KEEP(*(.bss.{symbol}))")
        sections.append(f"  }} > {name}")
        sections.append(f'  ASSERT(SIZEOF({section}) == LENGTH({name}), "Incorrect {name} layout")')
    return memory, sections
