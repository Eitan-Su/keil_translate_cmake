"""Verified CMSIS components for GCC. No network access during conversion."""

import hashlib
from pathlib import Path
import re
import sys
import zipfile


ROOT = Path(__file__).resolve().parent
BUNDLE = (ROOT if getattr(sys, "frozen", False) else ROOT / ".cache") / "cmsis-core.zip"
LPC_PACK = "Keil.LPC1700_DFP.2.7.2"
LPC_FILES = ("Device/Include/LPC17xx.h", "Device/Include/system_LPC17xx.h", "LICENSE")
# Version of the ARM.CMSIS Pack, not Cversion of the CORE component.
COMPONENTS = {
    LPC_PACK: "3d580b5dd5fd97b847480589891eddeab9342113df41c939d0a82a363abd5602",
    "5.4.0": "7a19ad703eabcf507b6ba2239d4f164d71b125ac353f7c8186ce0c3a9f4b2503",
    "5.7.0": "79eb4763e1df2dfdc73597c7dde42f9357cbebc329dc48b55403908bb3809637",
    "5.8.0": "191c67cc0937d0dbf560b66f6568f291b8a56e50b0b4c4202e14cf7a8d40120c",
    "5.9.0": "24559a7092e793e4db807b65a4519719e2f0012047b41cc2fc68faa313a5ff42",
    "6.1.0": "4e8a686c43f90f9b2c5be999f7309c1a2abb05e59d65f89bd6ef0be1b45b838a",
    "6.2.0": "1636700c2bd925b0c65b8276c09b8f146c3e5b44d521ffb1e844d7c4e5f1b058",
    "ARM.CMSIS.6.2.0": "99c98a4489bbb710e9e862672ecb8d5c5eefccf4bd55191151c5afa67bdf8a72",
    "ARM.CMSIS-FreeRTOS.11.2.0": "3365752278fb052373a450a1a5a31376fc5738722441b332b9649aa1b85f5531",
}


def digest(files: dict[str, bytes]) -> str:
    return hashlib.sha256(b"".join(
        name.encode() + b"\0" + hashlib.sha256(data).digest()
        for name, data in sorted(files.items())
    )).hexdigest()


def read_component(archive: zipfile.ZipFile, version: str) -> dict[str, bytes]:
    members = [m for m in archive.infolist() if m.filename.startswith(version + "/")]
    if sum(m.file_size for m in members) > 8 * 1024 * 1024:
        raise ValueError("CMSIS 资源超过预期大小")
    files = {m.filename.split("/", 1)[1]: archive.read(m) for m in members}
    if len(members) != len(files) or digest(files) != COMPONENTS[version]:
        label = version if version.startswith(("ARM.", "Keil.")) else "ARM.CMSIS." + version
        raise ValueError(f"{label} 组件文件校验失败")
    return files


def lpc_headers(device, cpu, pack_id, versions, includes, sources, destination):
    """只为使用旧 Keil 全局头文件的 LPC175x/6x 提供完整的一组设备与内核声明。"""
    if (not re.fullmatch(r"LPC17[56]\d(?:[A-Z]\w*)?", device, re.I) or cpu != "cortex-m3"
            or pack_id not in ("", LPC_PACK) or versions):
        return []
    local = {Path(p).resolve() for p in includes} | {p.parent for p in sources}
    if any((d / h).is_file() for d in local for h in
           ("LPC17xx.h", "lpc17xx.h", "system_LPC17xx.h", "system_lpc17xx.h", "core_cm3.h")):
        return []
    if not any(p.name.lower() == "system_lpc17xx.c" and p.is_file()
               and re.search(r'(?im)^\s*#\s*include\s*["<]lpc17xx\.h[">]',
                             p.read_text(encoding="utf-8", errors="ignore")) for p in sources):
        return []
    if not BUNDLE.is_file():
        raise ValueError(f"缺少 {LPC_PACK} 和 ARM.CMSIS.5.9.0，请执行 python tools/prepare_cmsis.py")
    dest = Path(destination)
    with zipfile.ZipFile(BUNDLE) as archive:
        files = read_component(archive, LPC_PACK)
    core = stage(cpu, {"5.9.0"}, list(local), dest)
    if not core:
        raise ValueError("LPC17xx 需要匹配的 CMSIS 内核头文件")
    output = dest / "cmake" / "sources" / LPC_PACK
    output.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        path = output / name
        path.write_bytes(data)
        # Windows 下两个拼写指向同一文件。大小写敏感系统保留兼容入口。
        if name.endswith(".h") and not (output / name.lower()).exists():
            (output / name.lower()).write_text(f'#include "{name}"\n', encoding="utf-8")
    return [output.resolve(), core]


def requested_versions(root, target: str) -> set[str]:
    versions = set()
    for component in root.findall(".//RTE/components/component"):
        targets = {t.get("name") for t in component.findall(".//targetInfo")}
        if targets and target not in targets:
            continue
        package = component.find("package")
        if (component.get("Cclass") == "CMSIS" and component.get("Cgroup") == "CORE"
                and package is not None and package.get("vendor") == "ARM" and package.get("name") == "CMSIS"):
            versions.add(package.get("version", ""))
    return versions


def _legacy_cm4(include: Path) -> bool:
    # This incomplete upstream 5.4.0 distribution has no RTE package reference.
    names = ("cmsis_armcc.h", "cmsis_armclang.h", "cmsis_compiler.h",
             "cmsis_version.h", "core_cm4.h", "mpu_armv7.h")
    if not all((include / name).is_file() for name in names):
        return False
    files = {n: (include / n).read_bytes().replace(b"\r\n", b"\n") for n in names}
    return digest(files) == "766a54034af9c054ed653fe7898aa15698a8f6d8226622cc9a7860b5bdc175a7"


def _has_legacy_gcc(header: Path) -> bool:
    # CMSIS 3/4 supplies GCC intrinsics in core_cmInstr.h and core_cmFunc.h.
    # A later RTE CORE entry can coexist with this self-contained SDK.
    text = header.read_text(encoding="utf-8", errors="ignore")
    dependencies = set(re.findall(r'(?m)^[ \t]*#[ \t]*include[ \t]*[<"](\w+\.h)[>"]', text))
    if not {"core_cmInstr.h", "core_cmFunc.h"} <= dependencies:
        return False
    for name in {header.name, *(n for n in dependencies if n.startswith("core_cm"))}:
        path = header.parent / name
        if not path.is_file():
            return False
        body = text if path == header else path.read_text(encoding="utf-8", errors="ignore")
        if "__GNUC__" not in body or "cmsis_gcc.h" in body or "cmsis_compiler.h" in body:
            return False
    return True


def stage(cpu: str, versions: set[str], includes: list[Path], dest: Path) -> Path | None:
    """Append missing headers only. Keep existing SDK and installed Pack files first."""
    core = re.fullmatch(r"cortex-m(\d+(?:plus)?)", cpu.lower())
    if not core or len(versions) > 1:
        return None
    header = f"core_cm{core[1]}.h"
    local = {p.resolve() for p in includes if (p / header).is_file()}
    if len(local) > 1 or (local and any((p / "cmsis_gcc.h").is_file() for p in includes)):
        return None
    version = next(iter(versions), "")
    if not versions and header == "core_cm4.h" and local and _legacy_cm4(next(iter(local))):
        version = "5.4.0"
    if version not in COMPONENTS or not re.fullmatch(r"\d+\.\d+\.\d+", version):
        return None
    if version == "5.4.0" and not (local and _legacy_cm4(next(iter(local)))):
        return None
    if local and _has_legacy_gcc(next(iter(local)) / header):
        return None
    if not BUNDLE.is_file():
        raise ValueError(f"缺少 ARM.CMSIS.{version} 内核文件，请先执行 python tools/prepare_cmsis.py")
    with zipfile.ZipFile(BUNDLE) as archive:
        files = read_component(archive, version)
    if version != "5.4.0":
        if header not in files:
            return None
        # Older SDKs may have their own incompatible copy. Never join two versions.
        for path in includes:
            for name in (header, "cmsis_compiler.h", "cmsis_gcc.h", "cmsis_version.h"):
                candidate = path / name
                if (candidate.is_file() and
                        candidate.read_bytes().replace(b"\r\n", b"\n") != files[name].replace(b"\r\n", b"\n")):
                    raise ValueError(f"工程头文件与 ARM.CMSIS.{version} 不匹配: {candidate}")
    if local:
        files = {name: data for name, data in files.items() if name in ("cmsis_gcc.h", "LICENSE.txt")
                 or name.startswith("m-profile/")}
    output = dest / "cmake" / "sources" / "CMSIS" / version
    for name, data in files.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return output.resolve()
