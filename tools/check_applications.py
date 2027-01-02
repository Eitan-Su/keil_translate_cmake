"""从原始 Keil 文件分别构建命令行和桌面固件，并核对应用实际使用的代码。"""

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from devices import pack_directory
from firmware_validation import image_suffixes, inspect_elf
from sdk_sources import BatchError, Workspace, digest, identity, load_catalog, snapshot


CATALOG = ROOT / "tools/application_projects.json"
MIDDLEWARE = ROOT / "tools/middleware_projects.json"
SUITES = {"applications": CATALOG, "middleware": MIDDLEWARE,
          "artery": ROOT / "tools/artery_projects.json", "boards": ROOT / "tools/board_projects.json"}
MODULES = {
    "FreeRTOS": ("vTaskStartScheduler", "vTaskSwitchContext", "xPortStartScheduler"),
    "RT-Thread": ("entry", "rtthread_startup", "rt_system_scheduler_start", "rt_schedule", "main_thread_entry"),
    "FatFs": ("f_mount", "f_open", "f_read", "f_write"),
    "FatFs-read": ("f_mount", "f_open", "f_read"),
    "FatFs-write": ("f_mount", "f_open", "f_write", "f_sync"),
    "lwIP": ("lwip_init", "tcpip_init", "tcp_input", "tcp_output", "ethernetif_init"),
    "LVGL": ("lv_init", "lv_timer_handler"),
    "NimBLE": ("ble_ll_init", "ble_hs_init", "ble_gap_adv_start"),
    "libmodbus": ("modbus_new_rtu", "modbus_receive", "modbus_reply"),
    "FreeModbus": ("eMBPoll", "eMBRTUReceive", "eMBRTUSend"),
}
HANDLERS = {11: "SVC_Handler", 14: "PendSV_Handler", 15: "SysTick_Handler"}


def source_inputs(project, target_name):
    # 独立读取 Keil 的组和文件开关，避免生成器漏掉整个组后仍能链接。
    targets = [t for t in ET.parse(project).findall("Targets/Target") if t.findtext("TargetName") == target_name]
    if len(targets) != 1:
        raise BatchError(f"目标缺失或重复: {project} · {target_name}")
    sources = []
    for group in targets[0].findall("Groups/Group"):
        if group.findtext("GroupOption/CommonProperty/IncludeInBuild") == "0":
            continue
        for file in group.findall("Files/File"):
            if file.findtext("FileOption/CommonProperty/IncludeInBuild") == "0":
                continue
            path = project.parent / file.findtext("FilePath", "").replace("\\", "/")
            if path.suffix.lower() in (".c", ".cc", ".cpp", ".cxx", ".s", ".asm"):
                sources.append(path.resolve())
    return sources


def check_sources(sources, commands, port=None, *, runtime=True, rte_sources=(), rte_root=None):
    # 只接受已知的启动汇编、CMSIS、编译器兼容副本和操作系统移植层替换。
    allowed = {"include_port.c", "stm32f4xx_it.c", "malloc.c", "sys.c", "iap.c", "usb_host_iap.c",
               "drv_uart1.cpp", "drv_iic1.cpp", "drv_spi.cpp", "lcd.cpp"}
    staged = {p.stem.lower() + "_" + hashlib.sha1(str(p).encode()).hexdigest()[:12] + p.suffix.lower(): p
              for p in sources if p.name.lower() in allowed}

    def key(path):
        name = path.name.lower()
        if name.startswith("startup_") and path.suffix.lower() in (".s", ".asm"):
            return path.stem.lower().removesuffix("_gcc")
        if name in ("arm_startup_nrf52.s", "gcc_startup_nrf52.s"):
            return "startup_nrf52"
        if name == "context_gcc.s" and path.parent.parent.parts[-2:] == ("libcpu", "arm"):
            return path.with_name("context_rvds.S").as_posix().casefold()
        if name in ("core_cm3.c", "core_cm3_gcc.c"):
            return "core_cm3.c"
        if name == "port.c" and ("freertos" in map(str.lower, path.parts)
                                 or path.parent.name in ("rtos", "RTOS_TaskSwitching")):
            return "FreeRTOS/port.c"
        if name in staged and path.parent.parts[-2:] == ("cmake", "sources"):
            return staged[name].as_posix().casefold()
        return path.as_posix().casefold()

    compiled = [Path(row["directory"], row["file"]).resolve() for row in commands]
    if runtime:
        helpers = [p for p in compiled if p.parts[-2:] == ("cmake", "gcc_runtime_compat.c")]
        if len(helpers) != 1:
            raise BatchError(f"运行时兼容文件数量错误: {helpers}")
        compiled.remove(helpers[0])
    # 组件包提供的编译单元未列在 Groups 中。每个文件只接受指定版本的本地包或本次生成的副本。
    rte = {}
    for relative in rte_sources:
        package, member = relative.split("/", 1)
        rte[(rte_root / relative).resolve()] = relative
        installed = pack_directory(package, [os.environ.get("CMSIS_PACK_ROOT")])
        if installed:
            rte[(installed / member).resolve()] = relative
    components = [p for p in compiled if p in rte]
    if Counter(rte[p] for p in components) != Counter(rte_sources):
        raise BatchError("RTE 组件编译清单与预期版本或数量不符")
    expected = Counter(map(key, sources))
    actual = Counter(key(p) for p in compiled if p not in rte)
    missing = expected - actual
    if missing:
        raise BatchError(f"编译清单缺失原工程源码: {list(missing)}")
    if actual != expected:
        raise BatchError(f"编译清单含预期之外的文件: {list(actual - expected)}")
    ports = [p for p in compiled if key(p) == "FreeRTOS/port.c"]
    ports.extend(p for p in components if p.name == "port.c")
    for wrapper in (p for p in compiled if p.name.lower() in staged and staged[p.name.lower()].name == "include_port.c"):
        # AT32 AC5 与 AC6 共用一个 include_port.c。生成副本中 GNU 分支必须引用实际文件。
        includes = re.findall(r'(?m)^\s*#include\s+"([^"\n]*/portable/GCC/[^"\n]*/port\.c)"',
                              wrapper.read_text(encoding="utf-8", errors="replace"))
        ports.extend((wrapper.parent / name).resolve() for name in includes)
    if port and (len(ports) != 1 or not ports[0].parent.as_posix().endswith("/" + port)
                 or not ports[0].is_file() or not ports[0].with_name("portmacro.h").is_file()):
        raise BatchError(f"FreeRTOS 移植层与预期 {port} 不符: {ports}")


def verify(build, row, case, sources):
    commands = json.loads((build / "compile_commands.json").read_bytes())
    rte_root = None
    if case.get("rte_sources") or case.get("recovered_sources") or case.get("component_sources"):
        cache = (build / "CMakeCache.txt").read_text(encoding="utf-8")
        home = re.findall(r"(?m)^CMAKE_HOME_DIRECTORY:INTERNAL=(.+)$", cache)
        if len(home) != 1:
            raise BatchError("无法确定 CMake 生成目录")
        rte_root = Path(home[0]) / "cmake/sources/RTE"
        conversion = json.loads((Path(home[0]) / "conversion-report.json").read_bytes())
        recovered = case.get("recovered_sources", [])
        if sorted(conversion.get("keil_build", {}).get("extra_sources", [])) != sorted(recovered):
            raise BatchError("从 Keil 链接记录补充的编译单元与预期不符")
        sources = sources + [(Path(row["project"]).parent / name).resolve() for name in recovered]
        components = [(Path(row["project"]).parent / name).resolve() for name in case.get("component_sources", ())]
        selected = [Path(a["path"]).resolve() for a in conversion["assets"]
                    if a["kind"] == "source" and a["source"] == "project"]
        if Counter(components) != Counter(selected):
            raise BatchError("本地组件清单与实际补充的编译单元不符")
        sources += components
    check_sources(sources, commands, case.get("port"), runtime=case.get("runtime", True),
                  rte_sources=case.get("rte_sources", ()), rte_root=rte_root)
    functions = {"main", *case["functions"]}
    for module in case["modules"]:
        functions.update(MODULES[module])
    elf = build / (row["output_name"] + ".elf")
    handlers = dict(HANDLERS) if "FreeRTOS" in case["modules"] else {}
    kwargs = {}
    if "NimBLE" in case["modules"]:
        # nRF52832 uses RTC1 as its FreeRTOS tick source.
        del handlers[15]
        handlers.update({17: "RADIO_IRQHandler", 33: "RTC1_IRQHandler"})
    if case["device"] in ("MM32F103RCT", "LPC1768") and "FreeRTOS" in case["modules"]:
        handlers = {11: "vPortSVCHandler", 14: "xPortPendSVHandler", 15: "xPortSysTickHandler"}
    if "RT-Thread" in case["modules"]:
        handlers = {14: "PendSV_Handler", 15: "SysTick_Handler"}
        kwargs["assembly_ends"] = {"PendSV_Handler": "rt_hw_context_switch_to"}
    if case["device"].startswith("M55M1") and not case.get("flash_vectors"):
        if "lwIP" in case["modules"]:
            handlers[16 + 63] = "EMAC0_IRQHandler"
        kwargs["runtime_vectors"] = "DTCM_VECTOR_TABLE"
    for slot, name in case.get("interrupts", {}).items():
        if int(slot) < 16 or handlers.setdefault(int(slot), name) != name:
            raise BatchError(f"外设中断向量编号冲突: {slot}")
    if "reservations" in case:
        kwargs["reservations"] = case["reservations"]
    if "hard_fault_handler_c" in functions:
        handlers[3] = "HardFault_Handler"
    if case.get("icg"):
        kwargs["flash_objects"] = {"u32ICG": (int(case["icg"], 0), 32)}
    report = inspect_elf(elf, row["regions"], functions=functions, handlers=handlers, **kwargs)
    if ("xPortSysTickHandler" in functions
            and report["functions"]["SysTick_Handler"] == report["functions"]["xPortSysTickHandler"]):
        raise BatchError(f"CMSIS 和 FreeRTOS 共用同一个 SysTick 入口: {elf}")
    flash = next(r for r in report["regions"] if r["kind"] == "flash")
    if (report["status"] != "verified" or report["vector_address"] != int(case["flash_start"], 0)
            or flash["length"] != int(case["flash_size"], 0)
            or report["initial_stack"] != int(case["stack"], 0)):
        raise BatchError(f"固件分区或栈顶与预期不符: {elf}")
    dma = next((r["symbols"] for r in report["regions"] if r.get("section") == ".ethernet_dma"), {})
    if dma != {k: int(v, 0) for k, v in case.get("dma", {}).items()}:
        raise BatchError(f"以太网 DMA 地址与预期不符: {elf}")
    pools = {name: address for r in report["regions"] if r.get("section") in (".ccm_pool", ".fsmc_pool")
             for name, address in r["symbols"].items()}
    if pools != {k: int(v, 0) for k, v in case.get("pools", {}).items()}:
        raise BatchError(f"内存池地址与预期不符: {elf}")
    fixed = {(r["symbol"], r["section"], r["init"]): (r["origin"], r["length"])
             for r in report["regions"] if r.get("symbol") and "init" in r}
    if fixed != {(name, ".kf_AT_" + name, "uninit"): (int(addr, 0), int(size, 0))
                 for name, (addr, size) in case.get("fixed", {}).items()}:
        raise BatchError(f"绝对地址对象或大小与预期不符: {elf}")
    images = {}
    for suffix in image_suffixes(report["regions"]):
        image = elf.with_suffix(suffix)
        if not image.is_file() or not image.stat().st_size:
            raise BatchError(f"缺少固件: {image}")
        images[suffix] = digest(image)
    return {"compiled": len(commands), "bytes": elf.with_suffix(".bin").stat().st_size,
            "sha256": images, **report}


def expected_targets(catalog):
    expected = {}
    for sdk in catalog:
        for path, cases in sdk["checks"].items():
            for case in cases if isinstance(cases, list) else [cases]:
                key = (sdk["id"], path, case["target"])
                if key in expected:
                    raise BatchError(f"检查目标重复: {key}")
                expected[key] = case
    return expected


def check_results(out, catalog_path=CATALOG, selected=()):
    def read(name):
        return json.loads((out / name).read_bytes())

    catalog = {sdk["id"]: sdk for sdk in load_catalog(catalog_path, selected, {})}
    expected = expected_targets(catalog.values())
    cli, desktop = read("summary.json"), read("desktop-results.json")
    if not read("integrity.json")["success"] or cli["sdk_errors"]:
        raise BatchError("SDK 输入校验或项目发现失败")
    builds = {(r["sdk"], r["project"], r["target"]): r for r in desktop["rows"] if r["passed"]}
    results = {(r["sdk"], r["relative_project"], r["target"]): r for r in cli["results"] if r["status"] == "success"}
    if (not expected or results.keys() != expected.keys() or builds.keys() != expected.keys()
            or len(cli["results"]) != len(expected) or len(desktop["rows"]) != len(expected)):
        raise BatchError("预期工程、批量构建和桌面构建清单不一致")
    inputs = read("plan.json")["sdks"]
    if inputs.keys() != catalog.keys():
        raise BatchError("工程来源清单发生变化")
    for sdk, info in inputs.items():
        if info["version"] != catalog[sdk]["version"] or Path(info["root"]).name != catalog[sdk]["source"]["root"]:
            raise BatchError(f"工程版本发生变化: {sdk}")
        if identity(snapshot(Path(info["root"]))) != info["fingerprint"]:
            raise BatchError(f"桌面构建后输入发生变化: {sdk}")
    records = []
    for key, case in expected.items():
        row, app = results[key], builds[key]
        if (row["version"] != inputs[key[0]]["version"]
                or Path(row["project"]) != Path(inputs[key[0]]["root"]) / key[1]):
            raise BatchError(f"工程来源与构建清单不符: {key}")
        sources = source_inputs(Path(row["project"]), row["target"])
        if row["device"] != case["device"] or app["device"] != case["device"] or len(sources) != case["sources"]:
            raise BatchError(f"器件或源文件数发生变化: {key}")
        record = {"sdk": key[0], "project": key[1], "target": key[2], "version": row["version"],
                  "rte_sources": len(case.get("rte_sources", ())),
                  "recovered_sources": len(case.get("recovered_sources", ())),
                  "component_sources": len(case.get("component_sources", ())),
                  "device": case["device"], "sources": len(sources), "modules": case["modules"]}
        for mode, build in (("cli", Path(row["job"]) / "b"), ("desktop", out / app["build"])):
            record[mode] = verify(build, row, case, sources)
        if record["cli"]["sha256"] != record["desktop"]["sha256"]:
            raise BatchError(f"命令行与桌面版生成的 BIN 或 HEX 内容有差异: {key}")
        records.append(record)
        print(f"{key[0]} · {key[1]} · {key[2]} · {len(sources)} 个源文件 · 两次验证通过")
    report = {"status": "passed", "projects": len({key[:2] for key in expected}),
              "targets": len(records), "sources": sum(r["sources"] for r in records),
              "rte_sources": sum(r["rte_sources"] for r in records),
              "recovered_sources": sum(r["recovered_sources"] for r in records),
              "component_sources": sum(r["component_sources"] for r in records),
              "tools": {name: info["version"] for name, info in read("context.json")["tools"].items()
                        if "version" in info},
              "hardware_tested": False, "results": records}
    Workspace(ROOT).json(out / "applications.json", report)
    print(f"{report['projects']} 个工程，{report['targets']} 个目标，"
          f"{report['sources']} 个项目组编译单元，{report['rte_sources']} 个 RTE 编译单元，"
          f"{report['recovered_sources']} 个由原链接记录确认的编译单元，"
          f"{report['component_sources']} 个由本地组件清单确认的编译单元")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=SUITES, default="applications")
    parser.add_argument("--sdk", action="append", default=[], help="只检查指定来源，可重复")
    parser.add_argument("--out", default=".cache/applications")
    parser.add_argument("--cache", default=".cache/sdk-cache")
    parser.add_argument("--desktop-out", help="单独存放桌面构建的目录，用于核对不同输出位置的固件")
    parser.add_argument("--verify-only", action="store_true", help="重新核对已有的两个构建目录")
    args = parser.parse_args()
    catalog = SUITES[args.suite]
    workspace = Workspace(ROOT)
    out = workspace.output(ROOT / args.out)
    if not args.verify_only:
        desktop = workspace.output(ROOT / args.desktop_out) if args.desktop_out else out
        if desktop != out:
            for base in (out, workspace.output(ROOT / args.cache)):
                if desktop.is_relative_to(base) or base.is_relative_to(desktop):
                    raise BatchError("独立桌面构建目录与批量输出或缓存目录重叠")
            workspace.claim(desktop, "desktop")
        workspace.claim(out, "results")
        workspace.json(out / "applications.json", {"status": "incomplete"})
        # 只有回归子进程固定时间，避免应用内的 __DATE__ 和 __TIME__ 使两份固件产生差异。
        env = dict(os.environ, SOURCE_DATE_EPOCH="1798848000")
        for command in (
            [sys.executable, "-B", "tools/prepare_freertos.py"],
            [sys.executable, "-B", "tools/prepare_cmsis.py"],
            [sys.executable, "-B", "tools/run_regression.py", "run", "--catalog", str(catalog),
             *(flag for sdk in args.sdk for flag in ("--sdk", sdk)),
             "--out", str(out), "--cache", args.cache, "--force"],
            ["node", "desktop/scripts/build-core.cjs"],
            ["node", "desktop/tests/sdk.cjs", str(out), str(desktop)],
        ):
            subprocess.run(command, cwd=ROOT, env=env, check=True)
    check_results(out, catalog, args.sdk)


if __name__ == "__main__":
    main()
