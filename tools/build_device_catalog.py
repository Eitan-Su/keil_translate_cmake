"""Rebuild Keil2CMake's offline device facts from pinned pack and SDK metadata."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from devices.pdsc import layout_for, profiles

LOCK = ROOT / "tools/device_sources.json"
CATALOG = ROOT / "devices/catalog.json"


def read_input(entry, cache, download):
    file = cache / entry["file"]
    if not file.exists() and download:
        with urlopen(Request(entry["url"], headers={"User-Agent": "Keil2CMake-catalog/1"}), timeout=60) as r:
            data = r.read(32 << 20)
    elif file.is_file():
        data = file.read_bytes()
    else:
        raise FileNotFoundError(f"Missing {file}. Use --download to populate this cache.")
    if hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise ValueError(f"Unexpected content for {file.name}. Review upstream changes before updating the lock.")
    if not file.exists():
        file.parent.mkdir(exist_ok=True, parents=True)
        file.write_bytes(data)
    return data


def artery_profiles(files):
    header, = [k for k in files if k.endswith(".h")]
    text = files[header].decode("utf-8", errors="replace")
    cpu = "Cortex-M" + re.search(r"#define\s+__CM(\d+)_REV", text)[1]
    fpu = "single" if re.search(r"#define\s+__FPU_PRESENT\s+1", text) else "none"
    for name in sorted(set(re.findall(r"!defined\s*\((AT32F\d{3}\w+)\)", text))):
        m = re.fullmatch(r"(AT32F(?:403A|\d{3}))[AP2]?[A-Z](\w)[A-Z]\d(?:_\d)?", name)
        if not m:
            raise ValueError(f"Unknown ArteryTek model syntax: {name}")
        linker = f"{m[1]}x{m[2]}_FLASH.ld"
        regions = []
        for kind, start, size in re.findall(
            r"^\s*(FLASH|RAM)\s*\(\w+\)\s*:\s*ORIGIN\s*=\s*(0x\w+),\s*LENGTH\s*=\s*(\d+)K",
            files[linker].decode("utf-8", errors="replace"), re.M
        ):
            regions.append(dict(name=kind, kind=kind.lower(), start=int(start, 0),
                                size=int(size) * 1024, default=True))
        if len(regions) != 2:
            raise ValueError(f"Unexpected MEMORY in {linker}")
        yield name, [dict(cpu=cpu, fpu=fpu, header=header, defines=[name], memory=regions, linker=linker)]


def gd32h7_profiles(files):
    for data in files.values():
        t = ET.fromstring(data).find("Targets/Target")
        name = t.findtext("TargetOption/TargetCommonOption/Device")
        cpu = t.findtext("TargetOption/TargetCommonOption/Cpu")
        if 'CPUTYPE("Cortex-M7")' not in cpu or "FPU3(DFPU)" not in cpu or t.findtext(".//Cads/VariousControls/Define") != "GD32H7XX":
            raise ValueError(f"Unexpected GD32H7xx demo configuration: {name}")
        regions = []
        for key, start, size in re.findall(r"(\w+)\((0x\w+),(0x\w+)\)", cpu):
            regions.append(dict(name=key, kind="flash" if "ROM" in key else "ram",
                                start=int(start, 0), size=int(size, 0), default=key in ("IROM", "IRAM")))
        yield name, [dict(cpu="Cortex-M7", fpu="double", memory=regions, defines=["GD32H7XX"])]


def read_source(source, cache, download):
    kind = source["kind"]
    files = {i["file"]: read_input(i, cache, download) for i in source["inputs"]}
    if kind == "cmsis":
        return list(artery_profiles(files))
    if kind == "example":
        return list(gd32h7_profiles(files))
    data, = files.values()
    if kind in {"pack", "mirror"}:
        with ZipFile(io.BytesIO(data)) as archive:
            entry, = [p for p in archive.namelist() if p.lower().endswith(".pdsc")]
            data = archive.read(entry)
    package = ET.fromstring(data)
    if source["version"] not in [r.get("version") for r in package.findall("releases/release")]:
        raise ValueError(f"Missing pinned release in {list(files)}")
    return list(profiles(package))


def openocd(name, cpu):
    # Script candidates, relative to OpenOCD's scripts directory. Availability
    # depends on the installed release and any board-specific overrides.
    st = re.match(r"STM32(F[012347]|G[04]|H[57](?![RS])|L[014]|U5|WB(?!A|0)|WL(?![34])|C0)", name)
    if st:
        family = st[1].lower()
        return "stm32" + family + ("" if family in ("l0", "l1") else "x")
    targets = {
        "AT32F4": "artery/at32f4x", "APM32F0": "geehy/apm32f0x", "APM32F1": "geehy/apm32f1x",
        "APM32F4": "geehy/apm32f4x", "GD32E23": "gigadevice/gd32e23x",
        "NRF51": "nordic/nrf51", "NRF52": "nordic/nrf52",
        "MSP432": "ti/msp432", "MSPM0": "ti/mspm0", "TM4C": "ti/stellaris",
        "LPC11": "nxp/lpc11xx", "LPC17": "nxp/lpc17xx", "MK": "nxp/kx",
        "ATSAMD5": "microchip/same5x", "ATSAMD": "microchip/samdxx",
        "ATSAMC": "microchip/samdxx", "ATSAME5": "microchip/same5x",
        "ATSAMV": "microchip/samv", "ATSAME70": "microchip/samv",
        "XMC1": "infineon/xmc1xxx", "XMC4": "infineon/xmc4xxx", "CY8C6": "infineon/psoc6",
    }
    if name.startswith(("M05", "M03", "M45", "M48", "NUC1")):
        return "nuvoton/numicro-m4" if cpu == "Cortex-M4" else "nuvoton/numicro"
    return next((script for prefix, script in targets.items() if name.startswith(prefix)), None)


def aliases(records):
    """Enumerate exact, unambiguous package spellings once, for both engines."""
    candidates = defaultdict(set)
    for key, (name, _) in records.items():
        if key.startswith("NRF"):
            candidates[key.split("_")[0]].add(name)
            if key.startswith("NRF52"):
                # Nordic package prefix, e.g. QFAA or QIAA. Keep AA vs AB.
                for package in ("QF", "QI", "CA", "CK"):
                    for separator in ("_", "-", ""):
                        candidates[key[:8] + separator + package + key[-2:]].add(name)
        elif key.startswith("AT32") and re.search(r"_\d$", key):
            candidates[key.replace("_", "-")].add(name)
        elif key.startswith("ATSAM"):
            candidates[key[2:]].add(name)
        elif re.fullmatch(r"STM32\w{6}[A-Z]x\w*", name):
            base, suffix = key[:11], key[13:]
            if not suffix:
                candidates[base].add(name)
            for temp in "678":
                candidates[key[:12] + temp + suffix].add(name)
        elif re.fullmatch(r"MM32F\d{3}[A-Z]\w[TU]", key):
            candidates[key + "6"].add(name)
        elif re.fullmatch(r"(?:STM32|GD32|CH32|APM32|N32)[A-Z]\d{3}[A-Z][A-Z0-9]", key):
            for package in ("T6", "T7", "U6", "U7"):
                if key + package[0] + "X" not in records:
                    candidates[key + package].add(name)
        elif key.startswith("PY32") and name[-2] == "x":
            for package in "CFKRLSTW":
                for prefix in (package, package + "2"):
                    for suffix in ("", "P6", "U6", "T6"):
                        candidates[key[:-2] + prefix + key[-1] + suffix].add(name)
    # A short ST device name may identify several packages with identical facts.
    for k, names in candidates.items():
        if len(names) > 1 and k.startswith("STM32"):
            if len({json.dumps(records[n.upper()][1]) for n in names}) == 1:
                candidates[k] = {min(names)}
    return {k: sorted(v)[0] for k, v in sorted(candidates.items()) if k not in records and len(v) == 1}


def generate(lock, cache, download=False):
    records = {}
    sources = {}
    # The combined NuMicro and CAT1A packs supersede older family packs.
    order = sorted(lock, key=lambda k: (k in {"Nuvoton.NuMicro_DFP", "Infineon.CAT1A_DFP"}, k))
    with ThreadPoolExecutor(6) as pool:
        batches = pool.map(lambda key: read_source(lock[key], cache, download), order)
        for source, batch in zip(order, batches):
            metadata = lock[source]
            for name, cores in batch:
                key = name.upper()
                if key.startswith(("GENERIC", "ARMCM")) or key.endswith("SIM"):
                    continue
                # 雅特力的 CMSIS 包含原厂 GNU 链接脚本名。重叠时保留此信息。
                if key in records and lock[records[key][1]["source"]]["kind"] == "cmsis":
                    continue
                profile = dict(source=source, cores=cores)
                script = openocd(key, cores[0]["cpu"])
                if script:
                    profile["openocd"] = f"target/{script}.cfg"
                layout = "example" if metadata["kind"] == "example" else layout_for(key, cores)
                if layout:
                    profile["layout"] = layout
                records[key] = name, profile
    groups = {}
    for name, profile in sorted(records.values()):
        source = profile["source"]
        sources[source] = {k: v for k, v in lock[source].items() if k != "inputs"}
        group = groups.setdefault(json.dumps(profile), dict(models=[], **profile))
        group["models"].append(name)
    return dict(sources=dict(sorted(sources.items())), profiles=list(groups.values()), aliases=aliases(records))


def render(catalog):
    def lines(items):
        return ",\n".join("  " + item for item in items)
    def compact(value):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    def mapping(field):
        return lines(compact(k) + ":" + compact(v) for k, v in catalog[field].items())
    return ('{\n "sources":{\n' + mapping("sources") + '\n },\n "profiles":[\n'
            + lines(map(compact, catalog["profiles"])) + '\n ],\n "aliases":{\n'
            + mapping("aliases") + '\n }\n}\n')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", type=Path, default=ROOT / ".cache/presets")
    p.add_argument("--download", action="store_true", help="download missing pinned inputs over HTTPS")
    p.add_argument("--check", action="store_true", help="compare output with the committed catalog")
    args = p.parse_args()
    catalog = generate(json.loads(LOCK.read_text(encoding="utf-8")), args.cache, args.download)
    output = render(catalog)
    if args.check:
        if CATALOG.read_text(encoding="utf-8") != output:
            raise SystemExit("Catalog is out of date.")
    else:
        CATALOG.write_text(output, encoding="utf-8", newline="\n")
    print(sum(len(p["models"]) for p in catalog["profiles"]), "models,", len(catalog["aliases"]), "aliases,",
          len({s["vendor"] for s in catalog["sources"].values()}), "vendors")


if __name__ == "__main__":
    main()
