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
    elif re.match(r"^(?:[DI]TCM|[ISHD]?RAM|HMCRAM|HSRAM)", key):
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

    memory = [region for attrs in regions.values() if (region := _memory(attrs))]
    core = dict(cpu=cpu, fpu=fpu, memory=memory)
    if pname:
        core["name"] = pname
    if defines:
        core["defines"] = list(dict.fromkeys(defines))
    if header and re.fullmatch(r"[\w.-]+\.h", header, re.ASCII):
        core["header"] = header
    if processor.get("Dtz") == "TZ" or any(r["name"].endswith("_NS") for r in memory):
        core["trustzone"] = True
    return core


def profiles(package: ET.Element):
    """Yield Dname and Dvariant records, preserving each processor separately."""
    def visit(node, parents):
        nodes = parents + [node]
        model = node.get("Dvariant") or node.get("Dname")
        if model:
            names = dict.fromkeys(p.get("Pname") for n in nodes for p in n.findall("processor")
                                  if p.get("Pname"))
            cores = [c for name in names or [""] if (c := _core(nodes, name))]
            # NSING.N32G45x_DFP 1.0.7 repeats the N32G455 selector on
            # the N32G457 subfamily. Retain the shared N32G45X selector.
            if model.startswith("N32G457"):
                for core in cores:
                    if "N32G455" in core.get("defines", []):
                        core["defines"].remove("N32G455")
            if cores:
                yield model.strip(), cores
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
            return startup[0] if len(startup) == 1 else None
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
    if key.startswith(("ATSAME70", "ATSAMV70", "ATSAMV71")):
        return "tcm"
    return ""
