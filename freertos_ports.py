"""仅为已核对的 RVDS 移植层匹配同版 FreeRTOS GCC 文件。转换时不联网。"""

from dataclasses import dataclass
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

    @property
    def name(self):
        return f"{self.version}/{self.arch}"

    @property
    def url(self):
        return f"https://raw.githubusercontent.com/FreeRTOS/FreeRTOS-Kernel/{self.commit}/portable/GCC/{self.arch}"

    def verify(self, files):
        if not isinstance(files, dict) or set(files) != {"port.c", "portmacro.h"}:
            raise ValueError(f"FreeRTOS {self.name} 文件清单错误")
        for name, expected in (("port.c", self.source_hash), ("portmacro.h", self.header_hash)):
            text = files[name]
            if not isinstance(text, str) or hashlib.sha256(text.encode()).hexdigest() != expected:
                raise ValueError(f"FreeRTOS {self.name}/{name} 校验失败")


PORTS = (
    Port("10.3.1", "ARM_CM4F", "88e32327e975ddde97c390bc5b6c1f8e7d9d239e", (
        "d9498025e648f21ff3f79ce91048ffcb606b74d170c48fd4a902113c9431fe09",
    ), "41538311e845a7b4b6e8227b595c63b0d6c1e7b1ffd196104b57339d6c5ba3f7",
       "203df13c4041a32d681ece9884e3e0e5fda00814ec40d3d644b15b3e7e3eb0e4"),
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
    paths = (kernel / "include/FreeRTOS.h", kernel / "include/task.h", kernel / "tasks.c",
             rvds / "port.c", rvds / "portmacro.h")
    return hashlib.sha256(b"\0".join(p.read_bytes().replace(b"\r\n", b"\n") for p in paths)).hexdigest()


def match(rvds: Path, cpu: str) -> Port | None:
    if rvds.parent.name.lower() != "rvds":
        return None
    allowed = {"ARM_CM4F": ("cortex-m4", "cortex-m7"), "ARM_CM3": ("cortex-m3",)}
    if cpu.lower() not in allowed.get(rvds.name, ()):
        return None
    portable = rvds.parent.parent
    kernel = portable.parent if portable.name.lower() == "portable" else portable
    try:
        fingerprint = input_digest(kernel, rvds)
    except FileNotFoundError:
        return None
    return next((port for port in PORTS if port.arch == rvds.name and fingerprint in port.inputs), None)


def stage(port: Port, destination: Path) -> Path:
    if not BUNDLE.is_file():
        raise ValueError(f"缺少 FreeRTOS {port.name} GCC 文件，请先执行 python tools/prepare_freertos.py")
    bundle = json.loads(BUNDLE.read_bytes())
    files = bundle.get(port.name) if isinstance(bundle, dict) else None
    port.verify(files)
    output = destination / "cmake" / "sources" / "FreeRTOS" / port.name
    output.mkdir(parents=True, exist_ok=True)
    for name in ("port.c", "portmacro.h"):
        (output / name).write_bytes(files[name].encode())
    return output.resolve()
