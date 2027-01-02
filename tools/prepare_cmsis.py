"""Build the offline CMSIS-Core and RTOS2 bundle from pinned Arm releases and licenses."""

import hashlib
from pathlib import Path
import sys
import tempfile
import time
import urllib.request
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cmsis_core import BUNDLE, COMPONENTS, LPC_FILES, LPC_PACK, read_component
import cmsis_rtos


PACKS = {
    LPC_PACK: "6de5a2386ae9f54b115a7146744d4de4297a4130803bf20ce7dd8be5c36dafe2",
    "5.7.0": "dfbef8fe3eda38298b3f84b13f403af66437de9522b41a65e4e99aee34ed163a",
    "5.8.0": "edc336bd30100f6d44d9224abf0a40d4970bdd1da03bbc986d03ae82ed95cec4",
    "5.9.0": "14b366f2821ee5d32f0d3bf48ef9657ca45347261d0531263580848e9d36f8f4",
    "6.1.0": "dc17a0fb64d02d71319790bf566badad784cc5bcf60ed05644259dc6a832693a",
    "6.2.0": "a1d8521ba9526b37e8953c04d64136fd2d122ef7d3daea07db7ea10a710b359b",
    cmsis_rtos.FREERTOS: "e0f9524aec07191e31daedeb5b905a947cdcb36f2c8d7df11ea1324594e6cc6c",
}
LEGACY = "https://raw.githubusercontent.com/ARM-software/CMSIS_5/0b521765067ac87b142cd96b5f578ffb399090cc"
PREFIX = "CMSIS/Core/Include/"


def download(url, path, limit):
    for attempt in range(3):
        try:
            digest = hashlib.sha256()
            with urllib.request.urlopen(url, timeout=60) as response, path.open("wb") as output:
                while chunk := response.read(1024 * 1024):
                    if output.tell() + len(chunk) > limit:
                        raise ValueError("CMSIS 下载超过预期大小")
                    digest.update(chunk)
                    output.write(chunk)
            return digest.hexdigest()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def component(version, tmp):
    path = tmp / "download"
    if version == "5.4.0":
        for name in ("LICENSE.txt", PREFIX + "cmsis_gcc.h"):
            download(f"{LEGACY}/{name}", path, 128 * 1024)
            yield Path(name).name, path.read_bytes()
        return
    package = version if version in cmsis_rtos.FILES or version == LPC_PACK else "ARM.CMSIS." + version
    url = f"https://www.keil.com/pack/{package}.pack"
    # Core and RTOS2 share one ARM.CMSIS pack. Only reuse a verified file in this temporary directory.
    verified = tmp / (package + ".pack")
    if not verified.exists():
        if download(url, path, 128 * 1024 * 1024) != PACKS[package.removeprefix("ARM.CMSIS.")]:
            raise ValueError(f"{package} 归档校验失败")
        if package == cmsis_rtos.CMSIS:
            path = path.replace(verified)
    else:
        path = verified
    with zipfile.ZipFile(path) as pack:
        if version == LPC_PACK:
            for name in LPC_FILES:
                yield Path(name).name, pack.read(name)
            return
        for name in pack.namelist():
            if version in cmsis_rtos.FILES:
                if (name in cmsis_rtos.FILES[version] or (version == cmsis_rtos.FREERTOS
                        and name.startswith(cmsis_rtos.HEADERS) and name.endswith(".h"))):
                    yield name, pack.read(name)
            elif name in ("LICENSE", "LICENSE.txt"):
                yield "LICENSE.txt", pack.read(name)
            elif name.startswith(PREFIX) and name.endswith(".h"):
                relative = name[len(PREFIX):]
                if "/" not in relative or relative.startswith("m-profile/"):
                    yield relative, pack.read(name)


def verify(path):
    with zipfile.ZipFile(path) as archive:
        for version in COMPONENTS:
            read_component(archive, version)


def prepare():
    if BUNDLE.is_file():
        try:
            verify(BUNDLE)
            return
        except (ValueError, zipfile.BadZipFile):
            print("CMSIS 缓存校验失败，重新获取官方组件", file=sys.stderr)
    BUNDLE.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUNDLE.parent) as tmp:
        path = Path(tmp) / BUNDLE.name
        with zipfile.ZipFile(path, "w") as archive:
            for version in COMPONENTS:
                print(version if version.startswith(("ARM.", "Keil.")) else f"ARM.CMSIS.{version}", flush=True)
                for name, data in component(version, Path(tmp)):
                    archive.writestr(zipfile.ZipInfo(f"{version}/{name}"), data, zipfile.ZIP_DEFLATED)
        verify(path)
        path.replace(BUNDLE)


if __name__ == "__main__":
    prepare()
    print("CMSIS 组件校验通过", ", ".join(COMPONENTS))
