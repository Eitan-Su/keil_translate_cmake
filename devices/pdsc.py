"""Read only Cortex-M device facts from CMSIS-Pack descriptions."""
from pathlib import PurePosixPath
import re
import xml.etree.ElementTree as ET


def _enabled(value):
    return value in ("1", "true")


def _memory(attrs):
    name = attrs.get("name") or attrs.get("id", "")
    key = attrs.get("id", name).upper()
    # Exclude peripheral windows, debug aliases, option bytes and placeholders.
    if attrs.get("alias") and not _enabled(attrs.get("default")):
        return None
    if re.match(r"^(?:IROM|IFLASH|FLASH|MAIN_FLASH|PROGRAM_FLASH)", key):
        kind = "flash"
    elif re.match(r"^(?:[DI]TCM|[ISHD]?RAM|HMCRAM|HSRAM|AXI_SRAM|AHB_SRAM|CCM_RAM)", key):
        kind = "ram"
    else:
        return None
    try:
        start, size = (int(attrs[k].strip(), 0) for k in ("start", "size"))
    except (KeyError, ValueError):
        return None
    if not 0 < size < 0x10000000 or start < 0 or start + size > 2**32:
        return None
    region = dict(name=name, kind=kind, start=start, size=size)
    default = _enabled(attrs.get("default"))
    startup = _enabled(attrs.get("startup"))
    if startup and kind == "flash":
        region["startup"] = True
    if default:
        region["default"] = True
    return region


def _compile_values(elem):
    for field in ("define", "Pdefine"):
        for token in re.split(r"[\s,;]+", elem.get(field, "")):
            if (re.fullmatch(r"[A-Za-z_]\w*", token, re.ASCII)
                    and token not in {"USE_STDPERIPH_DRIVER", "USE_HAL_DRIVER", "ewarm", "_RTE_"}):
                yield token


def _core(nodes, pname):
    processor = {}
    regions = {}
    defines = []
    header = ""
    for node in nodes:
        # Properties without Pname are shared. More specific properties override
        # individual fields, e.g. a device can set Dfpu and inherit Dcore.
        items = [e for e in node if not e.get("Pname") or e.get("Pname") == pname]
        for elem in sorted(items, key=lambda x: bool(x.get("Pname"))):
            if elem.tag == "processor":
                processor.update(elem.attrib)
            elif elem.tag == "memory":
                key = elem.get("name") or elem.get("id")
                regions.setdefault(key, {}).update(elem.attrib)
            elif elem.tag == "compile":
                if elem.get("header"):
                    header = PurePosixPath(elem.get("header").replace("\\", "/")).name
                defines.extend(_compile_values(elem))

    cpu = processor.get("Dcore", "")
    if not re.fullmatch(r"Cortex-M(?:0\+?|3|4|7|23|33|35P|52|55|85)", cpu):
        return None
    hardware = processor.get("Dfpu", "").strip()
    if cpu in {"Cortex-M0", "Cortex-M0+", "Cortex-M3", "Cortex-M23"} or hardware in {"NO_FPU", "0"}:
        fpu = "none"
    elif hardware == "DP_FPU":
        fpu = "double"
    elif hardware == "SP_FPU" or (hardware in {"1", "FPU"} and cpu in {"Cortex-M4", "Cortex-M33"}):
        fpu = "single"
    else:
        fpu = "unknown"

    # 新唐此子系列缺少 Dfpu。仅对厂商明确标为 Cortex-M4F 的系列启用单精度。
    if (fpu == "unknown" and cpu == "Cortex-M4" and header == "M471M_R1_S.h"
            and any("Cortex-M4F" in n.findtext("description", "") for n in nodes)):
        fpu = "single"
    memory = [region for attrs in regions.values() if (region := _memory(attrs))]
    core = dict(cpu=cpu, fpu=fpu, memory=memory)
    if cpu == "Cortex-M33" and processor.get("Ddsp") == "NO_DSP":
        core["dsp"] = False
    if cpu == "Cortex-M55" and processor.get("Dmve") in ("INT_MVE", "FP_MVE"):
        core["mve"] = processor["Dmve"]
    if pname:
        core["name"] = pname
    if defines:
        core["defines"] = list(dict.fromkeys(defines))
    if header and re.fullmatch(r"[\w.-]+\.h", header, re.ASCII):
        core["header"] = header
    if processor.get("Dtz") == "TZ" or any(r["name"].endswith("_NS") for r in memory):
        core["trustzone"] = True
    # GD32F1x0_DFP 3.2.1 漏标唯一的 IRAM1。显式禁用、别名和多区均不能推断。
    ram = [r for r in memory if r["kind"] == "ram"]
    if (nodes[-1].get("Dname") == "GD32F190R6" and len(ram) == 1
            and ram[0]["name"] == "IRAM1" and "default" not in regions["IRAM1"]):
        ram[0].update(default=True, basis="single-iram")
    # 有的器件只在各封装下声明 SRAM。要求所有封装给出完全相同的配置。
    if not ram and nodes[-1].tag == "device" and not any("RAM" in k.upper() for k in regions if k):
        variants = []
        for variant in nodes[-1].findall("variant"):
            child = _core(nodes + [variant], pname)
            variants.append([r for r in child["memory"] if r["kind"] == "ram"] if child else [])
        if (len(variants) >= 2 and all(v == variants[0] for v in variants)
                and sum(bool(r.get("default")) for r in variants[0]) == 1):
            memory.extend(dict(r, basis="variants") for r in variants[0])
    return core


def _mark_dedicated_banks(cores):
    # 仅处理 ST 明确为 CM7、CM4 指定独立 Flash Bank 和数据区的布局。
    # 同址共享、内核缺失或分区名称不符时仍须读取工程分区。
    if len(cores) != 2:
        return
    allocated = []
    expected = {"CM7": ("FLASH_Bank1", "RAM_D1"), "CM4": ("FLASH_Bank2", "RAM_D2")}
    for core in cores:
        names = expected.pop(core.get("name"), None)
        if not names or core.get("trustzone"):
            return
        for kind, name in zip(("flash", "ram"), names):
            r = primary_region(core, kind)
            if not r or r["name"] != name:
                return
            start, end = r["start"], r["start"] + r["size"]
            if any(start < b and a < end for a, b in allocated):
                return
            allocated.append((start, end))
    for core in cores:
        core["dedicated"] = True


def profiles(package: ET.Element):
    """Yield Dname and Dvariant records, preserving each processor separately."""
    def visit(node, parents):
        nodes = parents + [node]
        model = node.get("Dvariant") or node.get("Dname")
        if model:
            names = dict.fromkeys(p.get("Pname") for n in nodes for p in n.findall("processor")
                                  if p.get("Pname"))
            cores = [c for name in names or [""] if (c := _core(nodes, name))]
            if model.startswith("STM32H7"):
                _mark_dedicated_banks(cores)
            # NSING.N32G45x_DFP 1.0.7 repeats the N32G455 selector on
            # the N32G457 subfamily. Retain the shared N32G45X selector.
            if model.startswith("N32G457"):
                for core in cores:
                    if "N32G455" in core.get("defines", []):
                        core["defines"].remove("N32G455")
            # 旧版 Microchip 器件名在新版 DFP 中只剩 0xffffffff 占位符。
            # 这些项目必须使用原版资料，不能套用后缀为 B 的新修订版。
            placeholder = node.find("deprecated") is not None and not any(c["memory"] for c in cores)
            if cores and not placeholder:
                name = model.strip().lstrip("-")
                if name.startswith("AT32") and name.replace("-", "_") in cores[0].get("defines", ()):
                    name = name.replace("-", "_")
                yield name, cores
        for child in node:
            if child.tag in {"family", "subFamily", "device", "variant"}:
                yield from visit(child, nodes)

    for family in package.findall("devices/family"):
        yield from visit(family, [])


def primary_region(core, kind):
    """Return a single default region. Never merge distinct RAM/flash banks."""
    choices = [r for r in core["memory"] if r["kind"] == kind]
    if kind == "flash":
        startup = [r for r in choices if r.get("startup")]
        if startup:
            selected = [r for r in startup if r.get("default")] if len(startup) > 1 else startup
            return selected[0] if len(selected) == 1 else None
    return next((r for r in choices if r.get("default")), None)


def layout_for(model, cores):
    """Resolve constraints shared by embedded data and locally selected packs."""
    key = model.upper()
    if key.startswith("MIMXRT"):
        return "external"
    if len(cores) > 1 or key.startswith(("CY8C6", "MA35")):
        return "multicore"
    if any(c.get("trustzone") for c in cores):
        return "trustzone"
    if key.startswith(("ATSAME70", "ATSAMS70", "ATSAMV70", "ATSAMV71")):
        return "tcm"
    return ""
