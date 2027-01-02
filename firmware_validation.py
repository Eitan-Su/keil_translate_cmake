"""Structural checks for little-endian Cortex-M ELF firmware."""

from pathlib import Path
import re
import struct
import xml.etree.ElementTree as ET

from sdk_sources import BatchError
from memory_layout import primary_address


def target_regions(target: ET.Element, project_dir: Path | None = None) -> list[dict]:
    regions = []

    def add_memory(node, kind):
        # CubeMX can leave empty XML tags for unused overrides.
        size = (node.findtext("Size") or "").strip()
        origin = (node.findtext("StartAddress") or "").strip()
        if not size or not int(size, 0) or not origin:
            return False
        region = {"kind": kind, "origin": int(origin, 0), "length": int(size, 0)}
        if region not in regions:
            regions.append(region)
        return True

    memories = target.find(".//OnChipMemories")
    if memories is not None:
        for kind, nodes in (("flash", ("OCR_RVCT4", "IROM")), ("ram", ("OCR_RVCT9", "IRAM"))):
            address = primary_address(target, kind)
            full = memories.find(nodes[1])
            if address is not None and full is not None:
                first = int(full.findtext("StartAddress") or "0", 0)
                end = first + int(full.findtext("Size") or "0", 0)
                if first <= address < end:
                    regions.append({"kind": kind, "origin": address, "length": end - address})
                    continue
            if (kind == "flash" and target.findtext(".//ArmAdsMisc/StupSel") == "16"
                    and target.findtext(".//ArmAdsMisc/Ir2Chk") == "1"):
                nodes = ("OCR_RVCT5",)
            for name in nodes:
                node = memories.find(name)
                if node is not None and add_memory(node, kind):
                    break
        for name, kind, flag, override in (("IROM2", "flash", "Ir2Chk", "OCR_RVCT5"),
                                           ("IRAM2", "ram", "Im2Chk", "OCR_RVCT10")):
            enabled = target.findtext(".//ArmAdsMisc/" + flag)
            if enabled == "0":
                continue
            second = memories.find(override)
            if enabled == "1" and second is not None and add_memory(second, kind):
                continue
            node = memories.find(name)
            if node is not None:
                add_memory(node, kind)
    cpu = target.findtext("TargetOption/TargetCommonOption/Cpu", "")
    for prefix, kind in (("IROM", "flash"), ("IRAM", "ram")):
        if any(r["kind"] == kind for r in regions):
            continue
        for match in re.finditer(rf'{prefix}\d*\(\s*(0x[\da-f]+)\s*([,-])\s*(0x[\da-f]+)\s*\)', cpu, re.I):
            origin, value = int(match[1], 16), int(match[3], 16)
            regions.append({"kind": kind, "origin": origin, "length": value if match[2] == "," else value - origin + 1})
    if any(r["length"] <= 0 or r["origin"] < 0 or r["origin"] + r["length"] > 2 ** 32 for r in regions):
        raise BatchError("Invalid target memory region")
    # XMC1100 reserves the final word for SystemCoreClock in both the ARM
    # scatter and GNU scripts. It is not general-purpose SRAM or stack space.
    common = "TargetOption/TargetCommonOption/"
    device = target.findtext(common + "Device", "").strip().lstrip("-")
    if device.upper().startswith(("STM32F4", "STM32H7")):
        import devices
        from devices.stm32 import contiguous_sram, ethernet_dma, fixed_pools

        preset = devices.lookup(device)
        joined = contiguous_sram(target, preset)
        if joined:
            regions = [r for r in regions if r["kind"] != "ram"]
            regions.append({"kind": "ram", "origin": joined[0], "length": joined[1]})
        if project_dir is not None and not target.findtext(".//LDads/ScatterFile", "").strip():
            sources = [project_dir / node.findtext("FilePath", "").replace("\\", "/")
                       for group in target.findall("Groups/Group")
                       if group.findtext("GroupOption/CommonProperty/IncludeInBuild") != "0"
                       for node in group.findall("Files/File")
                       if node.findtext("FileOption/CommonProperty/IncludeInBuild") != "0"]
            regions.extend(fixed_pools(preset, sources, target.findtext("uAC6") == "0"))
            dma = ethernet_dma(preset, sources)
            if dma:
                regions.append(dma)
    if project_dir is not None and device.upper().startswith("M55M1"):
        from devices.nuvoton import M55_EXTRA, M55_MAIN, m55m1_layout

        scatter = project_dir / target.findtext(".//LDads/ScatterFile", "").strip().replace("\\", "/")
        if scatter.suffix.lower() == ".scf":
            def primary(kind):
                return next(((r["origin"], r["length"]) for r in regions if r["kind"] == kind), ())
            layout = m55m1_layout(scatter, primary("flash"), primary("ram"), target)
            regions = [dict(kind=k, origin=o, length=n) for k, (o, n) in zip(("flash", "ram"), M55_MAIN)]
            extra = M55_EXTRA[:2] if layout.flash_vectors else M55_EXTRA
            regions.extend(dict(kind=k, origin=o, length=n) for k, o, n in extra)
    if (re.fullmatch(r"XMC1100-[A-Z]\d{3}x0064", target.findtext(common + "Device", ""), re.I)
            and target.findtext(common + "PackID", "").startswith("Infineon.XMC1000_DFP.")
            and {"kind": "ram", "origin": 0x20000000, "length": 0x3FFC} in regions):
        regions.append({"kind": "reserved", "origin": 0x20003FFC, "length": 4, "symbol": "SystemCoreClock"})
    return regions


def effective_regions(target: list[dict], report: dict) -> list[dict]:
    """主区只能在原工程允许的范围内收窄。独立保留芯片专项检查所需的保留区。"""
    layout = report.get("memory_regions")
    if not layout:
        return target
    for region in layout:
        if "init" in region:
            continue
        available = [r for r in target if r["kind"] == region["kind"]]
        if available and not any(r["origin"] <= region["origin"]
                                 and region["origin"] + region["length"] <= r["origin"] + r["length"]
                                 for r in available):
            raise BatchError(f"生成分区超出 Keil 目标内存范围 {region}")
    return layout + [r for r in target if r["kind"] == "reserved"]


def image_suffixes(regions: list[dict]) -> list[str]:
    result = [".bin", ".hex"]
    for r in regions:
        if r.get("init") == "flash":
            if not re.fullmatch(r"\.kf_[a-zA-Z_][a-zA-Z0-9_]*", r["section"]):
                raise BatchError("Invalid image section name")
            result.append("." + r["section"][4:] + ".bin")
    return result


def inspect_elf(path: Path, regions: list[dict], *, functions=(), handlers=None,
                runtime_vectors=None, assembly_ends=None, flash_objects=None, reservations=None) -> dict:
    data = path.read_bytes()

    def require(condition, reason):
        if not condition:
            raise BatchError(f"ELF validation: {reason}")

    def read(format_name, offset):
        require(0 <= offset <= len(data) - struct.calcsize(format_name), "truncated ELF table")
        return struct.unpack_from(format_name, data, offset)

    require(data[:6] == b"\x7fELF\x01\x01", "expected ELF32 little-endian firmware")
    header = read("<16sHHIIIIIHHHHHH", 0)
    require(header[1:3] == (2, 40) and header[3] == 1, "expected ARM executable")
    require(header[9] == 32 and header[11] == 40, "unsupported ELF table entry size")
    require(header[12] > 0 and header[13] < header[12], "missing section table")
    sections = [read("<IIIIIIIIII", header[6] + i * header[11]) for i in range(header[12])]

    def contents(section):
        require(section[4] + section[5] <= len(data), "truncated ELF section")
        return data[section[4]:section[4] + section[5]]

    names = contents(sections[header[13]])

    def string(table, offset):
        end = table.find(b"\0", offset)
        require(0 <= offset <= end, "invalid string table offset")
        return table[offset:end].decode("utf-8", errors="replace")

    named = {string(names, s[0]): s for s in sections}
    symbols = {}
    symbol_sizes = {}
    symbol_metadata = {}
    handlers = handlers or {}
    required = set(functions) | set(handlers.values())
    code = {}
    if ".symtab" in named:
        symtab = named[".symtab"]
        require(symtab[6] < len(sections) and symtab[9] == 16 and symtab[5] % 16 == 0, "invalid symbol table")
        strings = contents(sections[symtab[6]])
        contents(symtab)
        for offset in range(symtab[4], symtab[4] + symtab[5], 16):
            name, value, size, info, other, index = read("<IIIBBH", offset)
            if name and index:
                key = string(strings, name)
                symbols[key] = value
                symbol_sizes[key] = size
                symbol_metadata[key] = (index, info)
                # STB_GLOBAL + STT_FUNC，排除弱别名、未定义引用和同名数据。
                if (key in required and info == 0x12 and size and value & 1 and index < len(sections)
                        and sections[index][2] & 6 == 6
                        and sections[index][3] <= (value & ~1)
                        and (value & ~1) + size <= sections[index][3] + sections[index][5]):
                    code[key] = (value, size)
    segments = [read("<IIIIIIII", header[5] + i * header[9]) for i in range(header[10])]
    loads = [s for s in segments if s[0] == 1 and s[5]]
    require(bool(loads), "missing loadable segments")
    require(any(s[6] & 1 and s[2] <= (header[4] & ~1) < s[2] + s[5] for s in loads), "entry outside executable segments")
    require(header[4] & 1, "reset entry is not Thumb")
    for segment in loads:
        require(segment[1] + segment[4] <= len(data) and segment[4] <= segment[5], "invalid load segment")

    def contains(address, size, kind=None):
        return any(region["kind"] != "reserved" and (kind is None or region["kind"] == kind) and region["origin"] <= address
                   and address + size <= region["origin"] + region["length"] for region in regions)

    def reserved_word(segment):
        section = named.get(".no_init")
        if not section or section[1] != 8 or segment[4] or segment[6] != 6:
            return False
        return any(r["kind"] == "reserved" and "symbol" in r
                   and segment[2] == r["origin"] == section[3] == symbols.get(r["symbol"])
                   and segment[5] == r["length"] == section[5] == symbol_sizes.get(r["symbol"])
                   for r in regions)

    complete = all(any(r["kind"] == kind for r in regions) for kind in ("flash", "ram"))
    reserved_segments = set()
    primary = next((r for r in regions if r["kind"] == "flash" and "init" not in r), None)
    for region in regions:
        if "init" in region:
            label, mode = region["section"], region["init"]
            require(re.fullmatch(r"\.kf_[a-zA-Z_][a-zA-Z0-9_]*", label) and
                    mode in ("copy", "zero", "uninit", "flash") and primary, "invalid generated section")
            section = named.get(label)
            start, capacity = region["origin"], region["length"]
            require(section and section[2] & 2 and section[3] == start and 0 < section[5] <= capacity,
                    f"missing or misplaced section {label}")
            size = section[5]
            noload = mode in ("uninit", "zero")
            require(section[1] == (8 if noload else 1), f"incorrect initialization type {label}")
            segments = [s for s in loads if s[2] <= start and start + size <= s[2] + s[5]]
            require(len(segments) == 1, f"missing or overlapping segment for {label}")
            segment = segments[0]
            delta = start - segment[2]
            if noload:
                require(segment[4] <= delta, f"unexpected load contents in {label}")
            else:
                require(delta + size <= segment[4] and segment[1] + delta == section[4]
                        and contains(segment[3] + delta, size, "flash"), f"invalid load range {label}")
            if mode == "flash":
                require(not section[2] & 1 and segment[3] + delta == start, f"invalid XIP section {label}")
                image = path.with_suffix("." + label.removeprefix(".kf_") + ".bin")
                require(image.is_file() and image.stat().st_size == size and image.read_bytes() == contents(section),
                        f"external image differs from ELF section {label}")
            if mode in ("copy", "zero"):
                key = "__kf_" + label.removeprefix(".kf_")
                require(symbols.get(key + "_start") == start and symbols.get(key + "_end") == start + size,
                        f"startup bounds differ from section {label}")
                if mode == "copy":
                    require(symbols.get(key + "_load") == segment[3] + delta and
                            primary["origin"] <= segment[3] + delta and
                            segment[3] + delta + size <= primary["origin"] + primary["length"],
                            f"startup source differs from load address for {label}")
            if region.get("symbol"):
                symbol = region["symbol"]
                require(symbols.get(symbol) == start and size == capacity == symbol_sizes.get(symbol)
                        and symbol_metadata[symbol][0] == sections.index(section), f"invalid fixed object {symbol}")
            continue
        if region.get("section") in (".ccm_pool", ".fsmc_pool"):
            section = named.get(region["section"])
            start, length = region["origin"], region["length"]
            require(section and section[1:4] == (8, 3, start) and section[5] == length,
                    "invalid fixed SRAM pool section")
            positions = sorted(region["symbols"].items(), key=lambda item: item[1])
            require(len(positions) == 2 and positions[0][1] == start
                    and start < positions[1][1] < start + length, "invalid fixed SRAM pool limits")
            for (name, address), limit in zip(positions, [positions[1][1], start + length]):
                require(symbols.get(name) == address and symbol_metadata[name] == (sections.index(section), 1)
                        and symbol_sizes[name] == limit - address, f"invalid SRAM placement for {name}")
            matching = [s for s in loads if s[2] == start and s[4] == 0 and s[5] == length and s[6] == 6]
            require(len(matching) == 1, "invalid SRAM pool load segment")
            reserved_segments.add(matching[0])
            continue
        if region["kind"] != "reserved" or region.get("section") != ".ethernet_dma":
            continue
        section = named.get(".ethernet_dma")
        require(section and section[1] == 8 and section[2] == 3 and section[3] == region["origin"]
                and section[5] <= region["length"], "invalid Ethernet DMA section")
        positions = sorted(region["symbols"].items(), key=lambda item: item[1])
        limits = [address for _, address in positions[1:]] + [section[3] + section[5]]
        for (name, address), limit in zip(positions, limits):
            require(symbols.get(name) == address and symbol_metadata[name] == (sections.index(section), 0x11)
                    and 0 < symbol_sizes[name] <= limit - address,
                    f"invalid Ethernet DMA placement for {name}")
        matching = [s for s in loads if s[2] == section[3] and s[4] == 0 and s[5] == section[5] and s[6] == 6]
        require(len(matching) == 1, "invalid Ethernet DMA load segment")
        reserved_segments.add(matching[0])
    if complete:
        for segment in loads:
            require(contains(segment[2], segment[5]) or reserved_word(segment) or segment in reserved_segments,
                    "load segment exceeds target memory")
            if segment[4]:
                require(contains(segment[3], segment[4]), "load image exceeds target memory")
    vector = next((named[name] for name in (".isr_vector", ".vectors", ".vector_table")
                   if name in named and named[name][5] >= 8), None)
    if vector is None:
        address = next((symbols[n] for n in ("__Vectors", "__gVectors", "g_pfnVectors", "__isr_vector") if n in symbols), None)
        vector = next((s for s in sections if s[3] == address and s[5] >= 8 and s[2] & 2), None)
    report = {"entry": header[4], "load_segments": len(loads), "regions": regions,
              "memory_checked": complete, "vector_checked": vector is not None,
              "hardware_tested": False}
    for section_name, size in (reservations or {}).items():
        section = named.get(section_name)
        # In the M55 BSP, .heap can include up to seven leading alignment bytes.
        symbol = "__StackTop" if section_name == ".stack" else "__HeapLimit"
        require(section and section_name in (".stack", ".heap") and 0 < size <= section[5] < size + 8
                and symbols.get("__" + section_name[1:].upper() + "_SIZE") == size
                and symbols.get(symbol) == section[3] + section[5] and symbols[symbol] % 8 == 0
                and contains(section[3], section[5], "ram"), f"invalid reservation for {section_name}")
        if section_name == ".stack":
            require(symbols.get("__StackLimit") == symbols[symbol] - size, "invalid stack limit")
        report.setdefault("reservations", {})[section_name] = size
    for name, (address, size) in (flash_objects or {}).items():
        index, info = symbol_metadata.get(name, (0, 0))
        require(0 < index < len(sections) and info == 0x11 and symbols[name] == address
                and symbol_sizes[name] == size and size > 0 and contains(address, size, "flash")
                and sections[index][1] == 1 and sections[index][2] & 2
                and sections[index][3] <= address and address + size <= sections[index][3] + sections[index][5]
                and any(s[2] == s[3] and s[2] <= address and address + size <= s[2] + s[4]
                        and s[1] - s[2] == sections[index][4] - sections[index][3] for s in loads),
                f"invalid Flash object {name}")
        report.setdefault("flash_objects", {})[name] = address
    if vector is not None:
        require(vector[1] == 1 and vector[2] & 2, "vector section is not allocated data")
        contents(vector)
        require(any(s[2] <= vector[3] and vector[3] + vector[5] <= s[2] + s[4]
                    and s[1] + vector[3] - s[2] == vector[4] for s in loads), "vectors are not in the load image")
        stack, reset = read("<II", vector[4])
        if reservations and ".stack" in reservations:
            require(stack == symbols["__StackTop"], "stack differs from vector table")
        require(reset == header[4], "vector reset differs from ELF entry")
        require(stack % 8 == 0, "initial stack is not 8-byte aligned")
        if complete:
            require(contains(stack - 4, 4, "ram"), "initial stack is outside target RAM")
            require(contains(vector[3], vector[5], "flash"), "vectors are outside target FLASH")
            require(vector[3] == min(r["origin"] for r in regions if r["kind"] == "flash" and "init" not in r),
                    "vectors do not start at target FLASH origin")
        report.update(vector_address=vector[3], initial_stack=stack)
    if required:
        # Some assembler routines have .type but no .size. Only accept the explicit
        # next global Thumb function in the same executable section as a bound.
        for name, end in (assembly_ends or {}).items():
            if name in code or name not in required:
                continue
            index, info = symbol_metadata.get(name, (0, 0))
            start, stop = symbols.get(name, 0), symbols.get(end, 0)
            require(0 < index < len(sections) and info == 0x12 and symbol_sizes[name] == 0
                    and symbol_metadata.get(end) == (index, info) and start & stop & 1
                    and sections[index][2] & 6 == 6 and sections[index][3] <= (start & ~1) < (stop & ~1)
                    and (stop & ~1) < sections[index][3] + sections[index][5]
                    and not any(start < value < stop and symbol_metadata[key] == (index, info)
                                for key, value in symbols.items()), f"invalid assembly bounds for {name}")
            code[name] = (start, stop - start)
        require(not (required - code.keys()), f"missing linked functions: {sorted(required - code.keys())}")
        for name, (address, size) in code.items():
            start = address & ~1
            require(any(s[6] & 1 and s[2] <= start and start + size <= s[2] + s[4] for s in loads),
                    f"function outside executable image: {name}")
        if runtime_vectors:
            # M55M1 switches VTOR in SystemInit. Check the Flash reset table above,
            # then the loadable copy of the DTCM table actually used for interrupts.
            index, info = symbol_metadata.get(runtime_vectors, (0, 0))
            require(vector and 0 < index < len(sections) and info == 0x11, "missing runtime vector table")
            section = sections[index]
            address, size = symbols[runtime_vectors], symbol_sizes[runtime_vectors]
            offset = section[4] + address - section[3]
            require(section[1] == 1 and section[2] & 2 and 64 <= size and size % 4 == 0
                    and section[3] <= address and address + size <= section[3] + section[5]
                    and contains(address, size, "ram") and read("<II", offset) == (stack, reset),
                    "invalid runtime vector table")
            copy = named.get(".copy.table")
            require(copy and copy[1] == 1 and copy[2] & 2 and copy[5] % 12 == 0
                    and contains(copy[3], copy[5], "flash")
                    and any(s[2] == s[3] and s[2] <= copy[3] and copy[3] + copy[5] <= s[2] + s[4]
                            and s[1] - s[2] == copy[4] - copy[3] for s in loads), "missing RAM copy table")
            entries = set(struct.iter_unpack("<III", contents(copy)))
            require(any(s[2] <= address and address + size <= s[2] + s[4]
                        and s[1] + address - s[2] == offset and contains(s[3], s[4], "flash")
                        and s[4] % 4 == 0 and (s[3], s[2], s[4] // 4) in entries for s in loads),
                    "missing runtime vector copy")
            report["runtime_vector_address"] = address
        elif vector:
            offset, size = vector[4], vector[5]
        for slot, name in handlers.items():
            require(vector and 0 <= slot < size // 4, f"missing vector for {name}")
            require(read("<I", offset + slot * 4)[0] == code[name][0], f"incorrect vector for {name}")
        report["functions"] = {name: code[name][0] for name in sorted(code)}
        report["handlers"] = handlers
    report["status"] = "verified" if complete and vector is not None else "review_required"
    return report
