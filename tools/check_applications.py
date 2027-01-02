"""从原始 Keil 文件分别构建命令行和桌面固件，并核对应用实际使用的代码。"""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from firmware_validation import inspect_elf
from sdk_sources import BatchError, Workspace, digest, identity, load_catalog, snapshot


CATALOG = ROOT / "tools/application_projects.json"
MODULES = {
    "FreeRTOS": ("vTaskStartScheduler", "vTaskSwitchContext", "xPortStartScheduler"),
    "FatFs": ("f_mount", "f_open", "f_read", "f_write"),
    "lwIP": ("lwip_init", "tcpip_init", "tcp_input", "tcp_output", "ethernetif_init"),
    "LVGL": ("lv_init", "lv_timer_handler"),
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


def check_sources(sources, commands, port=None):
    # 只有启动汇编、旧版 CMSIS 和 FreeRTOS 移植层允许对应的 GCC 文件替代。
    def key(path):
        name = path.name.lower()
        if name.startswith("startup_") and path.suffix.lower() in (".s", ".asm"):
            return path.stem.lower().removesuffix("_gcc")
        if name in ("core_cm3.c", "core_cm3_gcc.c"):
            return "core_cm3.c"
        if name == "port.c" and "FreeRTOS" in path.parts:
            return "FreeRTOS/port.c"
        return path.as_posix().casefold()

    compiled = [Path(row["directory"], row["file"]).resolve() for row in commands]
    expected, actual = Counter(map(key, sources)), Counter(map(key, compiled))
    missing = expected - actual
    if missing:
        raise BatchError(f"编译清单缺失原工程源码: {list(missing)}")
    unexpected = actual - expected
    extra = [p for p in compiled if key(p) in unexpected]
    if len(extra) != 1 or extra[0].parts[-2:] != ("cmake", "gcc_runtime_compat.c"):
        raise BatchError(f"编译清单含预期之外的文件: {extra}")
    ports = [p for p in compiled if key(p) == "FreeRTOS/port.c"]
    if port and (len(ports) != 1 or not ports[0].parent.as_posix().endswith("/" + port)
                 or not ports[0].with_name("portmacro.h").is_file()):
        raise BatchError(f"FreeRTOS 移植层与预期 {port} 不符: {ports}")


def verify(build, row, case, sources):
    commands = json.loads((build / "compile_commands.json").read_bytes())
    check_sources(sources, commands, case.get("port"))
    functions = {"main", *case["functions"]}
    for module in case["modules"]:
        functions.update(MODULES[module])
    elf = build / (row["output_name"] + ".elf")
    report = inspect_elf(elf, row["regions"], functions=functions,
                         handlers=HANDLERS if "FreeRTOS" in case["modules"] else {})
    flash = next(r for r in report["regions"] if r["kind"] == "flash")
    if (report["status"] != "verified" or report["vector_address"] != int(case["flash_start"], 0)
            or flash["length"] != int(case["flash_size"], 0)
            or report["initial_stack"] != int(case["stack"], 0)):
        raise BatchError(f"固件分区或栈顶与预期不符: {elf}")
    dma = next((r["symbols"] for r in report["regions"] if r.get("section") == ".ethernet_dma"), {})
    if dma != {k: int(v, 0) for k, v in case.get("dma", {}).items()}:
        raise BatchError(f"以太网 DMA 地址与预期不符: {elf}")
    images = {}
    for suffix in (".bin", ".hex"):
        image = elf.with_suffix(suffix)
        if not image.is_file() or not image.stat().st_size:
            raise BatchError(f"缺少固件: {image}")
        images[suffix] = digest(image)
    return {"compiled": len(commands), "bytes": elf.with_suffix(".bin").stat().st_size,
            "sha256": images, **report}


def check_results(out):
    def read(name):
        return json.loads((out / name).read_bytes())

    catalog = {sdk["id"]: sdk for sdk in load_catalog(CATALOG, [], {})}
    expected = {(sdk["id"], path, case["target"]): case
                for sdk in catalog.values() for path, case in sdk["checks"].items()}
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
                  "device": case["device"], "sources": len(sources), "modules": case["modules"]}
        for mode, build in (("cli", Path(row["job"]) / "b"), ("desktop", out / app["build"])):
            record[mode] = verify(build, row, case, sources)
        if record["cli"]["sha256"] != record["desktop"]["sha256"]:
            raise BatchError(f"命令行与桌面版生成的 BIN 或 HEX 内容有差异: {key}")
        records.append(record)
        print(f"{key[0]} · {key[1]} · {len(sources)} 个源文件 · 两次验证通过")
    report = {"status": "passed", "projects": len(records), "sources": sum(r["sources"] for r in records),
              "tools": {name: info["version"] for name, info in read("context.json")["tools"].items()
                        if "version" in info},
              "hardware_tested": False, "results": records}
    Workspace(ROOT).json(out / "applications.json", report)
    print(f"{report['projects']} 个工程，共 {report['sources']} 个原始编译单元")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=".cache/applications")
    parser.add_argument("--cache", default=".cache/sdk-cache")
    parser.add_argument("--desktop-out", help="单独存放桌面构建的目录，用于核对不同输出位置的固件")
    parser.add_argument("--verify-only", action="store_true", help="重新核对已有的两个构建目录")
    args = parser.parse_args()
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
            [sys.executable, "-B", "tools/run_regression.py", "run", "--catalog", str(CATALOG),
             "--out", str(out), "--cache", args.cache, "--force"],
            ["node", "desktop/scripts/build-core.cjs"],
            ["node", "desktop/tests/sdk.cjs", str(out), str(desktop)],
        ):
            subprocess.run(command, cwd=ROOT, env=env, check=True)
    check_results(out)


if __name__ == "__main__":
    main()
