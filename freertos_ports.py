"""仅为已核对的 RVDS 移植层匹配同版 FreeRTOS GCC 文件。转换时不联网。"""

from dataclasses import dataclass, replace
import hashlib
import json
from pathlib import Path
import sys


@dataclass(frozen=True)
class Port:
    version: str
    arch: str
    commit: str
    inputs: tuple[str, ...]
    source_hash: str
    header_hash: str
    # 个别厂商把处理函数的重命名放在 port.c 内，而非 FreeRTOSConfig.h。
    map_handlers: bool = False

    @property
    def name(self):
        return f"{self.version}/{self.arch}"

    @property
    def url(self):
        # V10.0.0 的标签仍使用拆分内核仓库之前的目录。
        root = "FreeRTOS/Source/" if self.version == "10.0.0" else ""
        return f"https://raw.githubusercontent.com/FreeRTOS/FreeRTOS-Kernel/{self.commit}/{root}portable/GCC/{self.arch}"

    def verify(self, files):
        if not isinstance(files, dict) or set(files) != {"port.c", "portmacro.h"}:
            raise ValueError(f"FreeRTOS {self.name} 文件清单错误")
        for name, expected in (("port.c", self.source_hash), ("portmacro.h", self.header_hash)):
            text = files[name]
            if not isinstance(text, str) or hashlib.sha256(text.encode()).hexdigest() != expected:
                raise ValueError(f"FreeRTOS {self.name}/{name} 校验失败")


_WCH_CM3 = "970846966b8c9d4cb3d96d0323de7156363a53e24eaeb06fef44da0880620c49"

PORTS = (
    # 此版上游 task.h 仍标作 V9.0.0。原工程的 RVDS 文件和 task.h 与 V10.0.0 一致，
    # FreeRTOS.h 与 tasks.c 启用了静态任务分配。只替换经过校验的移植层。
    Port("10.0.0", "ARM_CM3", "6883316a3bba6c6b044076285d01b5e767404c22", (
        "a1026052237d3bbb0a9d9f9ea213b93e067bdefcee9687629fbb9e1d11d4f666",
    ), "ad67cd0360a4da464c1524147b9d2748e7b5776bf3dd1f9e40b23692f5110294",
       "16c39aa9ae1940bc5af602057b7e024901cd603599ab59f4b597958a2be89946"),
    Port("10.3.1", "ARM_CM4F", "88e32327e975ddde97c390bc5b6c1f8e7d9d239e", (
        "d9498025e648f21ff3f79ce91048ffcb606b74d170c48fd4a902113c9431fe09",
    ), "41538311e845a7b4b6e8227b595c63b0d6c1e7b1ffd196104b57339d6c5ba3f7",
       "203df13c4041a32d681ece9884e3e0e5fda00814ec40d3d644b15b3e7e3eb0e4"),
    Port("10.4.3", "ARM_CM0", "9c048e0c71ee43630394981a86f5265bc57131e4", (
        "919201bd77f3153f6cfda559de9bc025f29c2d7459f09101776106a2de92fbdb",
    ), "805f6ae5eccc15787d9569b7e62de2bf97288a02baeff063ff9c27bc4d2a20b8",
       "41e68243d464f7b0ad900fec300519ea820041e2a4cebddb5cb42e291fdf60bd"),
    Port("10.4.3", "ARM_CM4F", "9c048e0c71ee43630394981a86f5265bc57131e4", (
        "cfb317791736667c3895eae0270f4309b34d890e8fd5e19aed8ca38077db5f65",
        "b680bebb409e3eee6b331e0711f6fbe66d43ec893833c852d339d85c670f0aaa",
    ), "057f2e1d6abd50188f1f8d001ff0337deb60d6cec9a6f86999b1f1a88eea447a",
       "f1f1a07b0345074533318e69678421c938bbb864de750c01017ec3a252ee853f"),
    Port("10.4.6", "ARM_CM3", "a4b28e35103d699edf074dfff4835921b481b301", (
        "6b8b9b77dff248a925e3e006625b31d0237ab7719a2200530d19f6f079529871",
        _WCH_CM3,
    ), "071be8fe9730009968c90d695dc6a08e796a9a0d0a82ec2688ecdc71297d4d30",
       "2800d83a54e7658978efae0b1f8401c73e6fdaf255b0337c1d977e6ca96aedae"),
    Port("10.4.6", "ARM_CM4F", "a4b28e35103d699edf074dfff4835921b481b301", (
        "e2816da0b624c24fa79ff59ceced408ac4a1df09d5ea6b7834204a637a27920a",
    ), "f2e0b40a5922b170a142f825344b8095b81eb9f34d69590b6c43431bb1e09589",
       "4300960ac84f04945c0c6156cde3e92323032b401ccb57319a4893587649f7e8"),
    Port("10.5.1", "ARM_CM4F", "def7d2df2b0506d3d249334974f51e427c17a41c", (
        "37d0c5d7c10e9d4127c136d374c970aed5e8a83155432bd9f1a19e6582f51783",
    ), "ee4afc45a70fa95c43d476e9b8c1a25b9ee1cdb2a0121d5ba70d568d2133ca35",
       "2d60f05611bae671f753ccdeb1645878177d5a53756246ad63b416e093040a74"),
    Port("11.1.0", "ARM_CM7/r0p1", "dbf70559b27d39c1fdb68dfb9a32140b6a6777a0", (
        "1bb5d77f0da0174ba24a6b0d621bbdf83b7747c131065f142a373590ac126f7f",
        # GD32H7 工程的 RVDS 目录使用 GNU 源文件，头文件额外定义了 uint32_t。
        "67c5e96499b80b1330954432ab11f6af95ac1b41401719342e9065402e9e04d3",
    ), "00fb0acf49701eec9111abcf9abe505ba8d1c03873252704ae7c167b9744ee5b",
       "f29aa263c6e25665362e22073f113a6224381e69c607b93e35abba08dea1e5e6"),
    Port("11.1.0", "ARM_CM3", "dbf70559b27d39c1fdb68dfb9a32140b6a6777a0", (
        "3f2d23209bf559555c4d8e89337fe24e306a77285c338f0f5913563d54174457",
        # 工业记录仪使用带中文注释的同版内核，按独立文件集校验。
        "0357daeb6824def591942839db472cba4dbbbbb2a5796401c854b4449a2f4b8c",
    ), "037f78c536c8cf8dff0cc46b5a0f11e997fdbed1828ad6072a18d4848d7a9f3b",
       "8cd1066faa43ef966ec0e971dabdd82b5f2f00bd38ea86de84969dd7833072f7"),
)

ROOT = Path(__file__).resolve().parent
BUNDLE = (ROOT if getattr(sys, "frozen", False) else ROOT / ".cache") / "freertos-ports.json"


def input_digest(kernel: Path, rvds: Path) -> str:
    # 只归一化行尾，禁止仅凭版本宏覆盖已修改的任务调度、汇编或中断处理代码。
    include, tasks = kernel / "include", kernel / "tasks.c"
    if not include.exists() and not tasks.exists():
        include, tasks = kernel / "inc", kernel / "src/tasks.c"
    elif include.is_dir() and not tasks.exists():
        tasks = kernel / "source/tasks.c"
    paths = (include / "FreeRTOS.h", include / "task.h", tasks,
             rvds / "port.c", rvds / "portmacro.h")
    return hashlib.sha256(b"\0".join(p.read_bytes().replace(b"\r\n", b"\n") for p in paths)).hexdigest()


def match(rvds: Path, cpu: str) -> Port | None:
    arch = "ARM_CM7/r0p1" if rvds.parts[-2:] == ("ARM_CM7", "r0p1") else rvds.name
    compiler = rvds.parent.parent if "/" in arch else rvds.parent
    if compiler.name.lower() != "rvds":
        return None
    allowed = {"ARM_CM4F": ("cortex-m4", "cortex-m7"), "ARM_CM3": ("cortex-m3",),
               "ARM_CM0": ("cortex-m0", "cortex-m0plus"), "ARM_CM7/r0p1": ("cortex-m7",)}
    if cpu.lower() not in allowed.get(arch, ()):
        return None
    portable = compiler.parent
    if any((portable / cc / arch).exists() for cc in ("GCC", "gcc")):
        return None
    kernel = portable.parent if portable.name.lower() == "portable" else portable
    try:
        fingerprint = input_digest(kernel, rvds)
    except FileNotFoundError:
        return None
    for port in PORTS:
        if port.arch == arch and fingerprint in port.inputs:
            return replace(port, map_handlers=True) if fingerprint == _WCH_CM3 else port
    return None


def stage(port: Port, destination: Path) -> Path:
    if not BUNDLE.is_file():
        raise ValueError(f"缺少 FreeRTOS {port.name} GCC 文件，请先执行 python tools/prepare_freertos.py")
    bundle = json.loads(BUNDLE.read_bytes())
    files = bundle.get(port.name) if isinstance(bundle, dict) else None
    port.verify(files)
    output = destination / "cmake" / "sources" / "FreeRTOS" / port.name
    output.mkdir(parents=True, exist_ok=True)
    for name in ("port.c", "portmacro.h"):
        content = files[name]
        if port.map_handlers and name == "port.c":
            content = ("#define vPortSVCHandler SVC_Handler\n"
                       "#define xPortPendSVHandler PendSV_Handler\n"
                       "#define xPortSysTickHandler SysTick_Handler\n" + content)
        (output / name).write_bytes(content.encode())
    return output.resolve()


def stage_flat(source: Path, cpu: str, includes, destination: Path, translate_cm0):
    """Handle audited projects which copied the RVDS files into kernel directories."""
    def data(path):
        return path.read_bytes().replace(b"\r\n", b"\n")

    directory = source.parent
    if cpu == "cortex-m3" and directory.name == "src" and directory.parent.name == "FreeRTOS":
        inc = directory.parent / "inc"
        gcc = directory.parent / "portable/GCC/ARM_CM3"
        rvds = directory.parent / "portable/RVDS/ARM_CM3"
        paths = [source, inc / "portmacro.h", gcc / "port.c", gcc / "portmacro.h"]
        if not all(p.is_file() for p in (*paths, rvds / "port.c", rvds / "portmacro.h", inc / "portable.h")):
            return None
        # FreeRTOS 9.0.0: portable.h includes the neighbouring portmacro.h with quotes.
        if (data(source) != data(rvds / "port.c") or data(inc / "portmacro.h") != data(rvds / "portmacro.h")
                or hashlib.sha256(b"\0".join(map(data, paths))).hexdigest() !=
                "83689262a253382e277057138d16e0e84dd4c2262d1fbae5c06ef39d43800c74"):
            return None
        name, code, header = "9.0.0/ARM_CM3", data(gcc / "port.c"), data(gcc / "portmacro.h")
    elif cpu == "cortex-m0" and directory.name == "rtos" and (directory / "portmacro.h").is_file():
        inc = directory
        header = data(inc / "portmacro.h")
        if hashlib.sha256(data(source) + b"\0" + header).hexdigest() != (
                "7070eb128b9eaada24f15af122c32f2141fc2f3107d0ebb06c62ac69e788ee89"):
            return None
        # MM32F031 has a custom SysTick reload and portMAX_DELAY. Translate only
        # the four assembler functions. Include the board's CMSIS before IRQ macros.
        original = data(source).decode().replace('#include "task.h"\n#include "delay.h"',
                                                 '#include "delay.h"\n#include "task.h"')
        translated, complete = translate_cm0(original)
        if not complete:
            raise ValueError("FreeRTOS ARM_CM0 汇编转换未完成")
        name, code = "10.1.1/ARM_CM0", translated.encode()
    else:
        return None
    if str(inc) not in includes or not (inc / "FreeRTOSConfig.h").is_file():
        return None
    output = destination / "cmake" / "sources" / "FreeRTOS" / name
    output.mkdir(parents=True, exist_ok=True)
    for path in inc.glob("*.h"):
        if path.is_file() and path.name != "portmacro.h":
            (output / path.name).write_bytes(path.read_bytes())
    (output / "port.c").write_bytes(code)
    (output / "portmacro.h").write_bytes(header)
    return inc, output.resolve()
