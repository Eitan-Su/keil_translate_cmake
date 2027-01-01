"""逐个生成、编译和检查离线目录的合成固件。专用分区只属于测试输入。"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import mkdtemp
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from firmware_validation import inspect_elf
from keil_to_cmake import GenerationOptions, KeilProjectToCMake
from sdk_sources import BatchError
from tools.check_device_presets import minimal_project


def reference_regions(profile, index):
    """从目录原始区域独立建立测试期望。多核共享主区在样本内分开使用。"""
    cores = profile["cores"]
    core = cores[index]
    layout = profile.get("layout", "")
    banks = core["memory"]

    def region(kind, start, size):
        return dict(kind=kind, origin=start, length=size)

    def select(kind):
        selected = [r for r in banks if r["kind"] == kind and r.get("default")]
        if kind == "flash":
            startup = [r for r in banks if r["kind"] == "flash" and r.get("startup")]
            if len(startup) == 1:
                selected = startup
            elif len(startup) > 1:
                selected = [r for r in startup if r.get("default")]
        if layout == "tcm" and kind == "ram":
            # SAM E/S/V7 本测试选用普通 SRAM，假设 TCM 关闭。
            selected = [r for r in banks if r["name"] in ("IRAM", "IRAM1")]
        if layout == "external" and kind == "flash":
            # i.MX RT 采用片内 ITCM 执行、DTCM 放置数据，不假设外接存储容量。
            selected = [r for r in banks if r["name"] == "SRAM_ITC"]
        if not selected:
            raise ValueError(f"无可用的 {kind} 测试区")
        block = selected[0]
        start, size = block["start"], block["size"]
        if len(cores) > 1 and all(
            any(r["kind"] == kind and r["start"] == start and r["size"] == size for r in c["memory"])
            for c in cores
        ):
            size = size // len(cores) & ~255
            start += index * size
        return region(kind, start, size)

    if profile["models"][0].upper().startswith("MA35"):
        # MA35 从片内 SRAM 装载 M4 固件。IROM 在此表示执行区，并非物理 Flash。
        memory, = banks
        half = memory["size"] // 2
        return [region("flash", memory["start"], half), region("ram", memory["start"] + half, half)]
    return [select("flash"), select("ram")]


def cases(catalog):
    for profile in catalog["profiles"]:
        for model in profile["models"]:
            for index, core in enumerate(profile["cores"]):
                name = core.get("name", "") if len(profile["cores"]) > 1 else ""
                mode = "device"
                if profile.get("layout"):
                    mode = "processor" if core.get("dedicated") else "project"
                yield dict(device=model, processor=name, mode=mode, core=core,
                           vendor=catalog["sources"][profile["source"]]["vendor"],
                           source=profile["source"], layout=profile.get("layout", ""),
                           regions=reference_regions(profile, index))


def fixture(case, *, include_regions=True):
    common = ""
    if case["processor"]:
        common += "<Pname>" + escape(case["processor"]) + "</Pname>"
    if include_regions and case["mode"] == "project":
        rom, ram = case["regions"]
        common += (f'<Cpu>IROM(0x{rom["origin"]:X},0x{rom["length"]:X}) '
                   f'IRAM(0x{ram["origin"]:X},0x{ram["length"]:X})</Cpu>')
    return minimal_project(escape(case["device"]), common)


def check_missing_partitions(case, work):
    # 保留处理器选择，检查工程分区缺失时的行为。
    project = work / "missing.uvprojx"
    project.write_text(fixture(case, include_regions=False), encoding="utf-8")
    converter = KeilProjectToCMake(str(project))
    if not converter.parse():
        raise ValueError(converter.last_error)
    preset = converter.device_preset
    if not preset or preset.model != case["device"] or preset.core != case["core"]:
        raise ValueError("移除工程分区后器件或内核识别有误")
    if converter.flash_length or converter.ram_length or converter._guess_gcc_linker_script():
        raise ValueError("缺少工程分区时误用了默认地址或其他开发板的链接脚本")


def source(core):
    checks = [f"!defined({name})" for name in core.get("defines", [])]
    checks.append("defined(__ARM_PCS_VFP)" if core["fpu"] == "none" else "!defined(__ARM_PCS_VFP)")
    if core["fpu"] in ("single", "double"):
        checks.append("!(__ARM_FP & 4)")
        checks.append("!(__ARM_FP & 8)" if core["fpu"] == "double" else "(__ARM_FP & 8)")
    if core.get("dsp") is False:
        checks.append("defined(__ARM_FEATURE_DSP)")
    if core.get("mve") == "FP_MVE":
        checks.append("!(__ARM_FEATURE_MVE & 2)")
    return f"""
#if {' || '.join(checks)}
#error Incorrect Cortex-M device macro, ABI, DSP or floating-point unit
#endif
extern unsigned int _estack;
static volatile unsigned int ticks;
static volatile unsigned int step = 1;
void Reset_Handler(void) {{ for (;;) ticks += step; }}
__attribute__((used, section(".isr_vector")))
const unsigned int vectors[] = {{(unsigned int)&_estack, (unsigned int)Reset_Handler}};
"""


def build(case, directory):
    work = Path(mkdtemp(dir=directory, prefix="case-"))
    result = {k: v for k, v in case.items() if k != "core"}
    log = work / "commands.log"
    try:
        project = work / "test.uvprojx"
        project.write_text(fixture(case), encoding="utf-8")
        (work / "main.c").write_text(source(case["core"]), encoding="utf-8")
        # 模拟 SDK 中其他开发板的链接脚本，所有目标都应忽略该布局。
        other = work / "another-board"
        other.mkdir()
        (other / "app.ld").write_text(
            "MEMORY {\n FLASH (rx) : ORIGIN = 0x0A000000, LENGTH = 16K\n"
            " RAM (rw) : ORIGIN = 0x22000000, LENGTH = 2K\n}\nSECTIONS {}\n", encoding="utf-8")
        if case["mode"] == "project":
            check_missing_partitions(case, work)
            result["missing_partitions_checked"] = True
        options = GenerationOptions(compiler="gcc", generator="Ninja", host_os="windows" if os.name == "nt" else "linux")
        converter = KeilProjectToCMake(str(project))
        if not converter.parse() or not converter.generate_cmake(str(work / "out"), generation_options=options):
            raise ValueError(converter.last_error)
        conversion = json.loads((work / "out/conversion-report.json").read_text(encoding="utf-8"))
        if [a["source"] for a in conversion["assets"] if a["kind"] == "linker_script"] != ["generated"]:
            raise ValueError("未按目标分区生成链接脚本")
        report = conversion["device_preset"]
        if (report["model"] != case["device"] or report["core"] != case["core"]
                or report["source"] != case["source"] or report["vendor"] != case["vendor"]):
            raise ValueError("器件、来源或处理器选择有误")
        for region in case["regions"]:
            expected = dict(start=region["origin"], size=region["length"])
            if (report["target_memory"][region["kind"]] != expected
                    or (region["kind"] in report["applied"]) != (case["mode"] != "project")):
                raise ValueError(f"分区来源或数值不符 {region}")
        cpu = case["core"]["cpu"].lower().replace("m0+", "m0plus")
        if not any(s.partition("+")[0] == f"-mcpu={cpu}" for s in report["cpu_options"]):
            raise ValueError(f"内核选项不符 {report['cpu_options']}")
        with log.open("w", encoding="utf-8") as handle:
            for cmd in (["cmake", "-S", "out", "-B", "build", "-G", "Ninja", "-DKEIL_GCC_COMPILER_CACHE=OFF"],
                        ["cmake", "--build", "build", "--parallel", "1"]):
                subprocess.run(cmd, cwd=work, stdout=handle, stderr=subprocess.STDOUT, timeout=120, check=True)
        elf = work / "build/Preset.elf"
        check = inspect_elf(elf, case["regions"])
        ram = case["regions"][1]
        if check["status"] != "verified" or check["initial_stack"] != (ram["origin"] + ram["length"]) & ~7:
            raise ValueError("ELF 向量、内存或初始栈验证失败")
        for suffix in (".bin", ".hex"):
            if not elf.with_suffix(suffix).stat().st_size:
                raise ValueError(f"{suffix} 为空")
        result.update(status=check["status"], initial_stack=check["initial_stack"], entry=check["entry"],
                      sha256=hashlib.sha256(elf.read_bytes()).hexdigest(), cpu_options=report["cpu_options"])
        shutil.rmtree(work)
    except (OSError, BatchError, ValueError, KeyError, subprocess.SubprocessError) as error:
        result.update(status="failed", error=str(error), directory=work.name)
        elf = work / "build/Preset.elf"
        if elf.is_file() and shutil.which("arm-none-eabi-readelf"):
            with log.open("a", encoding="utf-8") as handle:
                subprocess.run(["arm-none-eabi-readelf", "-lW", elf], stdout=handle, stderr=subprocess.STDOUT)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / ".cache/catalog-builds")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--shards", type=int, default=1)
    parser.add_argument("--index", type=int, default=0)
    parser.add_argument("--device", action="append", help="仅测试指定的目录名称，可多次使用")
    args = parser.parse_args()
    if not (0 <= args.index < args.shards and args.jobs > 0):
        parser.error("无效的分组或并发数")
    blob = (ROOT / "devices/catalog.json").read_bytes()
    selected = list(cases(json.loads(blob)))
    if args.device:
        unknown = set(args.device) - {c["device"] for c in selected}
        if unknown:
            parser.error(f"目录中未找到 {sorted(unknown)}")
        selected = [c for c in selected if c["device"] in args.device]
    selected = selected[args.index::args.shards]
    if not selected:
        parser.error("没有符合条件的目标")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    with (out / "results.jsonl").open("w", encoding="utf-8") as f, ThreadPoolExecutor(args.jobs) as pool:
        for i, row in enumerate(pool.map(lambda case: build(case, out), selected), 1):
            counts[row["status"]] += 1
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            if row["status"] != "verified":
                print(row["device"], row["processor"], row["error"], out / row["directory"], flush=True)
            if i % 100 == 0:
                f.flush()
                print(i, "/", len(selected), dict(counts), flush=True)
    summary = dict(models=len({c["device"] for c in selected}), targets=len(selected),
                   vendor_count=len({c["vendor"] for c in selected}), counts=dict(counts),
                   inputs=dict(Counter(c["mode"] for c in selected)), catalog_sha256=hashlib.sha256(blob).hexdigest(),
                   synthetic=True, hardware_tested=False, index=args.index, shards=args.shards)
    print(summary)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    if counts["verified"] != len(selected):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
