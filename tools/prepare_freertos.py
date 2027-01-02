"""为本地源码版或桌面打包准备固定版本的 GCC 移植层，保留上游 MIT 许可原文。"""

import json
from pathlib import Path
import sys
import tempfile
import time
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from freertos_ports import BUNDLE, PORTS


def download(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                return response.read(128 * 1024).decode().replace("\r\n", "\n")
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def prepare():
    if BUNDLE.exists():
        try:
            cached = json.loads(BUNDLE.read_bytes())
            if isinstance(cached, dict) and set(cached) == {port.name for port in PORTS}:
                for port in PORTS:
                    port.verify(cached[port.name])
                return
        except ValueError:
            pass
        print("缓存校验失败，重新下载固定版本的 FreeRTOS 移植层", file=sys.stderr)

    bundle = {}
    for port in PORTS:
        files = {name: download(f"{port.url}/{name}") for name in ("port.c", "portmacro.h")}
        port.verify(files)
        bundle[port.name] = files
    BUNDLE.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUNDLE.parent) as tmp:
        path = Path(tmp) / BUNDLE.name
        path.write_bytes(json.dumps(bundle, sort_keys=True).encode())
        path.replace(BUNDLE)


if __name__ == "__main__":
    prepare()
    print("FreeRTOS GCC 移植层校验通过", ", ".join(port.name for port in PORTS))
