"""A verified CMSIS-RTOS2 component set for Cortex-M4F projects."""

import hashlib
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zipfile

import cmsis_core


CMSIS = "ARM.CMSIS.6.2.0"
FREERTOS = "ARM.CMSIS-FreeRTOS.11.2.0"
PORT = "CM4_FP_AC6_GCC"
FILES = {
    CMSIS: ("CMSIS/RTOS2/Source/os_systick.c", "CMSIS/RTOS2/Include/os_tick.h",
            "CMSIS/RTOS2/Include/cmsis_os2.h", "ARM.CMSIS.pdsc", "LICENSE"),
    FREERTOS: ("CMSIS/RTOS2/FreeRTOS/Source/cmsis_os2.c", "CMSIS/RTOS2/FreeRTOS/Source/clib_os.c",
               "CMSIS/RTOS2/FreeRTOS/Source/freertos_evr.c", "Source/list.c", "Source/queue.c",
               "Source/tasks.c", "Source/event_groups.c", "Source/timers.c", "Source/portable/MemMang/heap_4.c",
               "Source/portable/GCC/ARM_CM4F/port.c", "ARM.CMSIS-FreeRTOS.pdsc", "LICENSE", "Source/LICENSE.md"),
}
HEADERS = ("CMSIS/RTOS2/FreeRTOS/Include/", "Source/include/", "Source/portable/GCC/ARM_CM4F/")

# tag, Pack, Cclass, Cgroup, Csub, Cvariant. No implicit heap or timing source.
REQUIRED = {
    ("api", CMSIS, "CMSIS", "OS Tick", None, None),
    ("api", CMSIS, "CMSIS", "RTOS2", None, None),
    ("component", CMSIS, "CMSIS", "OS Tick", "SysTick", None),
    ("component", FREERTOS, "CMSIS", "RTOS2", "FreeRTOS", "Cortex-M"),
    ("component", FREERTOS, "RTOS", "Config", None, "CMSIS RTOS2"),
    ("component", FREERTOS, "RTOS", "Core", None, "Cortex-M"),
    ("component", FREERTOS, "RTOS", "Event Groups", None, None),
    ("component", FREERTOS, "RTOS", "Heap", None, "Heap_4"),
    ("component", FREERTOS, "RTOS", "Timers", None, None),
}


def selected(rte, target):
    if rte is None:
        return {}
    result = {}
    for node in rte.findall("components/component") + rte.findall("apis/api"):
        targets = {t.get("name") for t in node.findall(".//targetInfo")}
        if targets and target not in targets:
            continue
        pack = node.find("package")
        if pack is None:
            return {}
        package = ".".join(pack.get(k, "") for k in ("vendor", "name", "version"))
        key = (node.tag, package, *(node.get(k) for k in ("Cclass", "Cgroup", "Csub", "Cvariant")))
        if key in result or key not in REQUIRED:
            return {}
        result[key] = node
    return result if result.keys() == REQUIRED else {}


def _definitions(selection, components):
    # Derive the macros and selected source list from the exact upstream PDSCs.
    macros, sources = [], set()
    for package, files in components.items():
        root = ET.fromstring(files[next(n for n in files if n.endswith(".pdsc"))])
        for (tag, pack, cls, group, sub, variant), request in selection.items():
            if package != pack:
                continue
            inherited = None
            if tag == "api":
                candidates = root.findall("apis/api")
            elif request.get("Cbundle"):
                bundles = [b for b in root.findall("components/bundle") if b.get("Cclass") == cls
                           and b.get("Cbundle") == request.get("Cbundle")]
                if len(bundles) != 1:
                    raise ValueError(f"无法确认 {package} 的组件集合")
                inherited = bundles[0].get("Cversion")
                candidates = bundles[0].findall("component")
            else:
                candidates = root.findall("components/component")
            matches = [c for c in candidates if c.get("Cclass", cls) == cls and c.get("Cgroup") == group
                       and c.get("Csub") == sub and c.get("Cvariant") == variant
                       and c.get("Cversion", inherited) == request.get("Cversion")
                       and all(c.get(a) == request.get(a) for a in ("condition", "Capiversion"))]
            if len(matches) != 1:
                raise ValueError(f"RTE 组件版本或条件与 {package} 不匹配: {group}")
            component = matches[0]
            macros.extend(re.findall(r"(?m)^\s*#define\s+(RTE_\w+)\b", component.findtext("RTE_Components_h", "")))
            for file in component.findall("files/file"):
                if (file.get("category") in ("source", "sourceC") and not file.get("attr")
                        and file.get("condition") in (None, PORT)):
                    sources.add((pack, file.get("name")))
    expected = {(pack, name) for pack, files in FILES.items() for name in files if name.endswith(".c")}
    if sources != expected or "RTE_RTOS_FreeRTOS_HEAP_4" not in macros:
        raise ValueError("RTE 组件清单与 Cortex-M4F、Heap_4 配置不匹配")
    return sorted(set(macros))


def stage(selection, includes: list[Path], sources: list[str], destination: Path):
    """Supply only verified missing files. Keep board configuration and installed Pack inputs."""
    def find(name):
        return {p / name for p in includes if (p / name).is_file()}

    if len(find("FreeRTOSConfig.h")) != 1 or len(find("stm32f4xx.h")) != 1:
        raise ValueError("CMSIS-RTOS2 需要工程提供唯一的 FreeRTOSConfig.h 和 STM32F4 设备头文件")
    if not cmsis_core.BUNDLE.is_file():
        raise ValueError("缺少 CMSIS-RTOS2 组件，请先执行 python tools/prepare_cmsis.py")
    with zipfile.ZipFile(cmsis_core.BUNDLE) as archive:
        components = {pack: cmsis_core.read_component(archive, pack) for pack in FILES}
    macros = _definitions(selection, components)
    output = destination.resolve() / "cmake" / "sources" / "RTE"
    directories, added = set(), []
    existing = [Path(p) for p in sources]
    for pack, files in components.items():
        for name, data in sorted(files.items()):
            path = output / pack / name
            if path.suffix == ".pdsc":
                continue
            local = (find(path.name) if path.suffix == ".h" else
                     {p for p in existing if p.name == path.name} if path.suffix == ".c" else set())
            if any(p.read_bytes().replace(b"\r\n", b"\n") != data.replace(b"\r\n", b"\n") for p in local):
                raise ValueError(f"工程文件与 {pack} 的组件不一致: {path.name}")
            if path.suffix == ".c" and local:
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            if path.suffix == ".h":
                directories.add(path.parent)
            elif path.suffix == ".c":
                added.append(path)
    if not find("RTE_Components.h"):
        header = output / "RTE_Components.h"
        header.write_text("\n".join(["#pragma once", '#define CMSIS_device_header "stm32f4xx.h"',
                                     *["#define " + macro for macro in macros], ""]), encoding="utf-8")
        directories.add(output)
    # CMSIS-Core 5.6 and 6.x name the same 12-byte field at SCB + 0x18
    # differently. Restrict the alias to os_systick.c and the verified Core header.
    cores = find("core_cm4.h")
    legacy = (len(cores) == 1 and hashlib.sha256(cores.pop().read_bytes().replace(b"\r\n", b"\n")).hexdigest()
              == "f5b63d52dd1557b15ca414cb59c264f595a7b5669db2a5878dffe22f4caedc8c")
    config = find("FreeRTOSConfig.h").pop().read_text(encoding="utf-8", errors="ignore")
    forward_tick = ("#define FREERTOS_CONFIG_H" in config
                    and re.findall(r"(?m)^[ \t]*#define[ \t]+xPortSysTickHandler[ \t]+(\w+)", config)
                    == ["SysTick_Handler"])
    if forward_tick:
        # cmsis_os2.c owns the exception, checks the scheduler and forwards to
        # the kernel. An inverse project alias would emit two SysTick_Handlers.
        (output / "cmsis_tick.h").write_text(
            '#include "FreeRTOSConfig.h"\n#undef xPortSysTickHandler\n', encoding="utf-8")
    return added, sorted(directories), legacy, forward_tick
