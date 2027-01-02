import hashlib
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zipfile

import cmsis_core as core
import cmsis_rtos as rtos
from keil_to_cmake import KeilProjectToCMake
from tools import prepare_cmsis


class ComponentTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.bundle = self.root / "cmsis-core.zip"
        self.out = self.root / "out"
        self.enterContext(patch.object(core, "BUNDLE", self.bundle))
        self.enterContext(patch.object(prepare_cmsis, "BUNDLE", self.bundle))

    def bundle_files(self, components):
        with zipfile.ZipFile(self.bundle, "w") as archive:
            for version, files in components.items():
                for name, data in files.items():
                    archive.writestr(version + "/" + name, data)
        values = {version: core.digest(files) for version, files in components.items()}
        self.enterContext(patch.dict(core.COMPONENTS, values, clear=True))

    def test_exact_target_core_version_and_installed_priority(self):
        root = ET.fromstring("""<Project><RTE><components>
          <component Cclass="CMSIS" Cgroup="CORE"><package vendor="ARM" name="CMSIS" version="5.8.0"/>
            <targetInfos><targetInfo name="Board"/></targetInfos></component>
          <component Cclass="CMSIS" Cgroup="CORE"><package vendor="ARM" name="CMSIS" version="6.2.0"/>
            <targetInfos><targetInfo name="Other"/></targetInfos></component>
        </components></RTE></Project>""")
        versions = core.requested_versions(root, "Board")
        self.assertEqual(versions, {"5.8.0"})
        self.assertFalse(core.requested_versions(root, "Missing"))
        self.assertIsNone(core.stage("cortex-m3", {"5.8.0", "6.2.0"}, [], self.out))
        self.assertIsNone(core.stage("cortex-m3", {"5.8.1"}, [], self.out))
        with self.assertRaisesRegex(ValueError, "prepare_cmsis"):
            core.stage("cortex-m3", versions, [], self.out)
        self.bundle_files({"5.8.0": {"core_cm3.h": b"cmsis\n", "cmsis_gcc.h": b"gcc", "LICENSE.txt": b"license"}})
        with patch("urllib.request.urlopen", side_effect=AssertionError("unexpected network")):
            prepare_cmsis.prepare()
            self.assertIsNone(core.stage("cortex-m4", versions, [], self.out))
            local = self.root / "core_cm3.h"
            local.write_bytes(b"other")
            with self.assertRaisesRegex(ValueError, "5.8.0"):
                core.stage("cortex-m3", versions, [self.root], self.out)
            local.write_bytes(b"cmsis\r\n")
            generated = core.stage("cortex-m3", versions, [self.root], self.out)
            self.assertEqual({p.name for p in generated.iterdir()}, {"cmsis_gcc.h", "LICENSE.txt"})
            (self.root / "cmsis_gcc.h").write_bytes(b"local")
            self.assertIsNone(core.stage("cortex-m3", versions, [self.root], self.out))
            self.assertEqual(local.read_bytes(), b"cmsis\r\n")

    def test_lpc17xx_fallback_needs_matching_cpu_and_missing_project_headers(self):
        source = self.root / "system_LPC17xx.c"
        source.write_text('#include "LPC17xx.h"\n')

        def stage(cpu="cortex-m3", package="", versions=()):
            return core.lpc_headers("LPC1768", cpu, package, versions, [self.root], [source], self.out)

        self.assertFalse(stage(cpu="cortex-m4"))
        self.assertFalse(stage(package="Keil.LPC1700_DFP.2.7.1"))
        self.assertFalse(stage(versions={"5.8.0"}))
        with self.assertRaisesRegex(ValueError, "prepare_cmsis"):
            stage()
        self.bundle_files({core.LPC_PACK: {"LPC17xx.h": b"header", "system_LPC17xx.h": b"system",
                                           "LICENSE": b"license"},
                           "5.9.0": {"core_cm3.h": b"cmsis", "cmsis_gcc.h": b"gcc"}})
        device, cmsis = stage(package=core.LPC_PACK)
        self.assertTrue((device / "lpc17xx.h").is_file())
        self.assertEqual((device / "LPC17xx.h").read_bytes(), b"header")
        self.assertEqual((device / "LICENSE").read_bytes(), b"license")
        self.assertEqual((cmsis / "core_cm3.h").read_bytes(), b"cmsis")
        (self.root / "LPC17xx.h").write_bytes(b"original")
        self.assertFalse(stage())

    def test_reject_unexpected_members_and_corrupt_downloads(self):
        self.bundle_files({"5.8.0": {"core_cm3.h": b"cmsis"}})
        with zipfile.ZipFile(self.bundle, "a") as archive:
            archive.writestr("5.8.0/../other.h", b"extra")
        with self.assertRaisesRegex(ValueError, "校验失败"):
            core.stage("cortex-m3", {"5.8.0"}, [], self.out)
        self.assertFalse(self.out.exists())
        original = self.bundle.read_bytes()
        with patch("urllib.request.urlopen", return_value=io.BytesIO(b"broken")):
            with self.assertRaisesRegex(ValueError, "归档校验失败"):
                prepare_cmsis.prepare()
        self.assertEqual(self.bundle.read_bytes(), original)

    def test_legacy_gcc_intrinsics_take_precedence_over_rte_core(self):
        # The GD32F30x Keil5 targets specify Pack 5.8.0 and ship older GCC-aware headers.
        main = self.root / "core_cm4.h"
        main.write_text("#ifdef __GNUC__\n#include <core_cmInstr.h>\n#include <core_cmFunc.h>\n"
                        "#include <core_cm4_simd.h>\n#endif\n")
        for name in ("core_cmInstr.h", "core_cmFunc.h", "core_cm4_simd.h"):
            (self.root / name).write_text("#ifdef __GNUC__\n#endif\n")
        with patch("urllib.request.urlopen", side_effect=AssertionError("unexpected network")):
            self.assertIsNone(core.stage("cortex-m4", {"5.8.0"}, [self.root], self.out))
            self.assertFalse(self.out.exists())
        simd = self.root / "core_cm4_simd.h"
        simd.write_text("#ifdef __GNUC__\n#include <cmsis_gcc.h>\n#endif\n")
        with self.assertRaisesRegex(ValueError, "prepare_cmsis"):
            core.stage("cortex-m4", {"5.8.0"}, [self.root], self.out)
        simd.unlink()
        with self.assertRaisesRegex(ValueError, "prepare_cmsis"):
            core.stage("cortex-m4", {"5.8.0"}, [self.root], self.out)

    def test_core_and_rtos_share_one_verified_download(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as pack:
            pack.writestr("CMSIS/Core/Include/core_cm4.h", b"cmsis")
            pack.writestr("CMSIS/RTOS2/Source/os_systick.c", b"systick")
            pack.writestr("LICENSE", b"license")
            pack.writestr("Other/input.c", b"other")
        digest = hashlib.sha256(data.getvalue()).hexdigest()
        with patch.dict(prepare_cmsis.PACKS, {"6.2.0": digest}), \
                patch("urllib.request.urlopen", return_value=io.BytesIO(data.getvalue())) as fetch:
            headers = dict(prepare_cmsis.component("6.2.0", self.root))
            tick = dict(prepare_cmsis.component(rtos.CMSIS, self.root))
        self.assertEqual(fetch.call_count, 1)
        self.assertEqual(headers, {"core_cm4.h": b"cmsis", "LICENSE.txt": b"license"})
        self.assertEqual(tick, {"CMSIS/RTOS2/Source/os_systick.c": b"systick", "LICENSE": b"license"})

    def test_exact_rtos_components_for_current_target_only(self):
        rte = ET.fromstring("<RTE><apis/><components/></RTE>")
        for tag, pack, cls, group, sub, variant in rtos.REQUIRED:
            vendor, name, version = pack.split(".", 2)
            node = ET.SubElement(rte.find(tag + "s"), tag, Cclass=cls, Cgroup=group)
            if sub:
                node.set("Csub", sub)
            if variant:
                node.set("Cvariant", variant)
            ET.SubElement(node, "package", vendor=vendor, name=name, version=version)
            ET.SubElement(node, "targetInfo", name="Board")
        self.assertEqual(rtos.selected(rte, "Board").keys(), rtos.REQUIRED)
        self.assertFalse(rtos.selected(rte, "Other"))
        heap = rte.find(".//component[@Cgroup='Heap']")
        for node, key, bad in ((heap, "Cvariant", "Heap_5"), (heap.find("package"), "version", "11.1.0"),
                               (heap.find("targetInfo"), "name", "Other")):
            original = node.get(key)
            node.set(key, bad)
            self.assertFalse(rtos.selected(rte, "Board"))
            node.set(key, original)
        rte.find("components").append(heap)
        self.assertFalse(rtos.selected(rte, "Board"))

    def test_installed_pack_selects_only_requested_heap_and_cpu(self):
        pdsc = self.root / "demo.pdsc"
        pdsc.write_text("""<package><components><bundle Cclass="RTOS" Cbundle="FreeRTOS">
          <component Cgroup="Heap" Cvariant="Heap_1"><files>
            <file category="sourceC" name="heap_1.c"/></files></component>
          <component Cgroup="Heap" Cvariant="Heap_4"><files>
            <file category="sourceC" name="heap_4.c"/>
            <file category="sourceC" condition="CM4_FP_AC6_GCC" name="cm4.c"/>
            <file category="sourceC" condition="CM0" name="cm0.c"/>
          </files></component></bundle></components></package>""", encoding="utf-8")
        for name in ("heap_1", "heap_4", "cm4", "cm0"):
            (self.root / (name + ".c")).touch()
        parser = KeilProjectToCMake(str(self.root / "board.uvprojx"))
        parser._search_pdsc_file(str(pdsc), "RTOS", "Heap", None, bundle="FreeRTOS",
                                 variant="Heap_4", port_condition=rtos.PORT)
        self.assertEqual([Path(p).name for p in parser.source_files], ["heap_4.c", "cm4.c"])

    def test_no_synthetic_board_config_or_mixed_kernel_files(self):
        with self.assertRaisesRegex(ValueError, "FreeRTOSConfig"):
            rtos.stage({}, [self.root], [], self.out)
        (self.root / "FreeRTOSConfig.h").write_bytes(
            b"#define FREERTOS_CONFIG_H\n#define xPortSysTickHandler SysTick_Handler\n")
        (self.root / "stm32f4xx.h").touch()
        (self.root / "FreeRTOS.h").write_bytes(b"modified")
        self.bundle_files({rtos.CMSIS: {"os_systick.c": b"tick"}, rtos.FREERTOS: {"FreeRTOS.h": b"release"}})
        with patch.object(rtos, "_definitions", return_value=["RTE_RTOS_FreeRTOS_HEAP_4"]):
            with self.assertRaisesRegex(ValueError, "FreeRTOS.h"):
                rtos.stage({}, [self.root], [], self.out)
            (self.root / "FreeRTOS.h").write_bytes(b"release")
            local = self.root / "os_systick.c"
            local.write_bytes(b"tick")
            sources, _, _, forward = rtos.stage({}, [self.root], [str(local)], self.out)
        self.assertEqual(sources, [])
        self.assertTrue(forward)
        output = self.out / "cmake/sources/RTE"
        self.assertIn("RTE_RTOS_FreeRTOS_HEAP_4", (output / "RTE_Components.h").read_text())
        self.assertIn("#undef xPortSysTickHandler", (output / "cmsis_tick.h").read_text())
