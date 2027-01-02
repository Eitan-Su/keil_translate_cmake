"""Offline Cortex-M catalog shared with the Keil2CMake desktop inspector."""
from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from .pdsc import layout_for, primary_region, profiles


@dataclass(frozen=True)
class Preset:
    model: str
    vendor: str
    source: str
    version: str
    kind: str
    match: str
    core: dict
    layout: str = ""
    openocd: str = ""

    def region(self, kind):
        return primary_region(self.core, kind) if self.core and not self.layout else None


@lru_cache(maxsize=1)
def _catalog():
    catalog = json.loads(Path(__file__).with_name("catalog.json").read_text(encoding="utf-8"))
    models = {name.upper(): (name, p) for p in catalog["profiles"] for name in p["models"]}
    return catalog["sources"], models, catalog["aliases"]


def pack_directory(pack_id, roots):
    parts = pack_id.split(".", 2)
    if len(parts) != 3 or not all(re.fullmatch(r"[\w-]+(?:\.[\w-]+)*", p, re.ASCII) for p in parts):
        return None
    for root in roots:
        if root:
            directory = Path(root).joinpath(*parts)
            if directory.is_dir():
                return directory
    return None


def pack_file(pack_dir, filename):
    root = pack_dir.resolve()
    path = (root / filename.replace("\\", "/")).resolve()
    return path if path.is_relative_to(root) else None


def _installed(pack_dir, names):
    """Only the exact installed release named by the target is eligible."""
    filename = f"{pack_dir.parent.parent.name}.{pack_dir.parent.name}"
    for path in (pack_dir / f"{filename}.pdsc", pack_dir / f"{filename}.{pack_dir.name}.pdsc"):
        if not path.is_file():
            continue
        if path.stat().st_size > 32 << 20:
            raise ValueError("PDSC exceeds 32 MiB")
        package = ET.parse(path)
        if (package.findtext("vendor"), package.findtext("name")) != (pack_dir.parent.parent.name, pack_dir.parent.name):
            raise ValueError("PDSC vendor or pack name differs from PackID")
        if pack_dir.name not in [r.get("version") for r in package.findall("releases/release")]:
            raise ValueError("PDSC does not contain the selected release")
        available = {model.upper(): (model, cores) for model, cores in profiles(package)}
        for key in names:
            if key in available:
                return available[key]
    return None


def _processor_key(name):
    # 仅合并同一内核的等价写法，保留 cm33_core0 与 cm33_core1 的区别。
    return re.sub(r"^CORTEX-M", "CM", name.strip().upper()).replace("CM0PLUS", "CM0P").replace("CM0+", "CM0P")


def _choose_core(cores, cpu, processor, defines):
    if processor:
        matches = [c for c in cores if _processor_key(c.get("name", "")) == _processor_key(processor)]
        if not matches:
            matches = [c for c in cores if _processor_key(c["cpu"]) == _processor_key(processor)]
    elif len(cores) == 1:
        return cores[0]
    else:
        matches = [c for c in cores if _processor_key(c["cpu"]) == _processor_key(cpu)]
        if len(matches) != 1:
            matches = [c for c in cores if any(d in defines for d in c.get("defines", [])
                                               if d.startswith(("CORE_", "CPU_"))
                                               or d in {"NRF_NETWORK", "NRF_APPLICATION"})]
    return matches[0] if len(matches) == 1 else {}


def lookup(device, *, cpu="", processor="", defines=(), pack_dir=None):
    model, _, pname = device.strip().lstrip("-").partition(":")
    key = model.strip().upper()
    if not key:
        return None
    sources, models, aliases = _catalog()
    match = "exact"
    if key in aliases:
        key = aliases[key].upper()
        match = "alias"
    family = None
    if re.fullmatch(r"NRF5\d{4}", key) and key not in models:
        choices = [k for k in models if k.startswith(key + "_")]
        selected = [k for k in choices if k in defines]
        if len(selected) == 1:
            key, match = selected[0], "define"
        elif choices:
            # E.g. nRF52832 AA and AB differ in both Flash and RAM.
            profile = models[choices[0]][1]
            data = sources[profile["source"]]
            core = profile["cores"][0]
            family = Preset(model, data["vendor"], profile["source"], data["version"], data["kind"],
                          "family", dict(cpu=core["cpu"], fpu=core["fpu"], memory=[]),
                          "density", profile.get("openocd", ""))

    name, profile = models.get(key, ("", {}))
    source = profile.get("source", "")
    info = sources.get(source, {})
    layout = profile.get("layout", "")
    cores = profile.get("cores", [])
    if pack_dir:
        requested = [key] if match == "define" else [model.strip().upper(), key]
        pair = _installed(pack_dir, requested)
        if pair:
            name, cores = pair
            source = f"{pack_dir.parent.parent.name}.{pack_dir.parent.name}"
            info = dict(vendor=info.get("vendor", pack_dir.parent.parent.name), version=pack_dir.name, kind="local")
            match = "pack"
            layout = layout_for(name, cores) or layout
    if not name:
        return family
    core = _choose_core(cores, cpu, pname or processor, defines)
    return Preset(name, info["vendor"], source, info["version"], info["kind"], match,
                  core, layout, profile.get("openocd", ""))


def layout_reason(preset, defines, scatter=""):
    """Layouts whose placement must come from the project or matching SDK."""
    if not preset.core:
        return "请在工程中指定处理器内核"
    if preset.layout and not preset.core.get("dedicated"):
        return {
            "multicore": "多核设备需指定各核的内存分区",
            "external": "外接 Flash 需提供开发板的链接脚本",
            "trustzone": "安全区与非安全区需使用工程分区",
            "density": "芯片有多种容量，请在工程中指定完整型号",
            "example": "官方示例采用专用分区，需核对工程内存",
            "tcm": "TCM 与 SRAM 容量由芯片设置决定，请指定工程分区",
        }[preset.layout]
    if scatter:
        return "工程指定了链接脚本，需保留原有分区"
    if any(re.fullmatch(r"(?:MBR_PRESENT|SOFTDEVICE_PRESENT|S1[0-9]{2}|.*BOOTLOADER.*|.*TRUSTZONE.*)", s.upper())
           for s in defines):
        return "固件保留区域需由工程指定"
    return ""
