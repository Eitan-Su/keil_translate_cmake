"""Convert minimal Keil targets with Device only. Check the linked ELF independently."""
import csv
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from firmware_validation import inspect_elf

CASES = ROOT / "tests/samples/presets.csv"
OUT = ROOT / ".cache/device-checks"


def minimal_project(device, common="", options=""):
    return f"""<Project><Targets><Target><TargetName>Preset</TargetName>
<TargetOption><TargetCommonOption><Device>{device}</Device>{common}
<OutputName>Preset</OutputName></TargetCommonOption>{options}</TargetOption>
<Groups><Group><GroupName>App</GroupName><Files><File><FileName>main.c</FileName>
<FileType>1</FileType><FilePath>main.c</FilePath></File></Files></Group></Groups>
</Target></Targets></Project>"""


def expected_regions(row):
    return [dict(kind=k, origin=int(row[k + "_start"], 0), length=int(row[k + "_bytes"]))
            for k in ("flash", "ram")]


def run(row):
    model = row["device"]
    work = OUT / model
    work.mkdir(parents=True, exist_ok=True)
    project = work / "test.uvprojx"
    project.write_text(minimal_project(model), encoding="utf-8")
    hard = int(row["fpu"] != "none")
    (work / "main.c").write_text(f"""
#if !defined({row['define']}) || defined(__ARM_PCS_VFP) != {hard}
#error wrong device macro or float ABI
#endif
extern unsigned int _estack;
static volatile unsigned int ticks;
void Reset_Handler(void) {{ for (;;) ++ticks; }}
__attribute__((used, section(".isr_vector")))
const unsigned int vectors[] = {{(unsigned int)&_estack, (unsigned int)Reset_Handler}};
""", encoding="utf-8")
    with (work / "commands.log").open("w", encoding="utf-8") as log:
        def command(*args):
            subprocess.run(args, cwd=work, stdout=log, stderr=subprocess.STDOUT, timeout=120, check=True)

        try:
            command(sys.executable, "-B", ROOT / "keil_to_cmake.py", project, "--destination", work / "out",
                    "--compiler", "gcc", "--host-os", "windows" if os.name == "nt" else "linux", "--generator", "Ninja")
            command("cmake", "-S", "out", "-B", "build", "-G", "Ninja", "-DKEIL_GCC_COMPILER_CACHE=OFF")
            command("cmake", "--build", "build", "--clean-first", "--parallel", "1")
            firmware = inspect_elf(work / "build/Preset.elf", expected_regions(row))
            if firmware["status"] != "verified":
                raise ValueError("ELF requires review")
            preset = json.loads((work / "out/conversion-report.json").read_text(encoding="utf-8"))["device_preset"]
            return dict(device=model, vendor=preset["vendor"], model=preset["model"], source=preset["source"],
                        options=preset["cpu_options"], firmware=firmware)
        except (OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
            return dict(device=model, error=str(error), log=str(log.name))


def main():
    with CASES.open(encoding="utf-8") as csvfile, ThreadPoolExecutor(2) as pool:
        results = list(pool.map(run, csv.DictReader(csvfile)))
    failed = [r for r in results if r.get("error")]
    vendors = {r["vendor"] for r in results if r.get("vendor")}
    print(f"{len(results)-len(failed)}/{len(results)} synthetic firmware checks, {len(vendors)} vendors")
    (OUT / "summary.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    if failed or len(vendors) != 16:
        for result in failed:
            print(result["device"], result["error"])
            print(Path(result["log"]).read_text(encoding="utf-8", errors="replace")[-1500:])
        raise SystemExit(1)


if __name__ == "__main__":
    main()
