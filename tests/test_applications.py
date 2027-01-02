from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

import devices
from devices.stm32 import contiguous_sram, ethernet_dma, ethernet_sections
from firmware_validation import target_regions
from keil_to_cmake import KeilProjectToCMake
from sdk_sources import BatchError, load_catalog
from tools.check_applications import CATALOG, check_sources, source_inputs


class ApplicationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.project = self.root / "app.uvprojx"

    def test_pinned_projects_and_minimum_coverage(self):
        catalog = load_catalog(CATALOG, [], {})
        cases = []
        for sdk in catalog:
            source = sdk["source"]
            commit = source["url"].split("/")[-1]
            self.assertRegex(commit, "^[0-9a-f]{40}$")
            self.assertTrue(source["root"].endswith("-" + commit))
            self.assertEqual(sdk["version"], commit[:12])
            for path, case in sdk["checks"].items():
                self.assertTrue(path.endswith((".uvprojx", ".uvproj")))
                self.assertTrue(case["functions"])
                self.assertEqual("FreeRTOS" in case["modules"], bool(case.get("port")))
                cases.append(case)
        self.assertGreaterEqual(len(catalog), 6)
        self.assertGreaterEqual(len(cases), 8)
        self.assertGreaterEqual(sum(c["sources"] for c in cases), 890)
        counts = Counter(m for c in cases for m in c["modules"])
        self.assertGreaterEqual(counts, Counter(FreeRTOS=6, FatFs=3, lwIP=3, LVGL=1))
        self.assertTrue(any({"FreeRTOS", "FatFs", "lwIP"} <= set(c["modules"]) and c.get("dma")
                            for c in cases))

    def test_all_enabled_sources_must_compile_once(self):
        self.project.write_text(r"""<Project><Targets><Target><TargetName>App</TargetName>
          <Groups><Group><Files>
            <File><FilePath>app\main.c</FilePath></File><File><FilePath>inc\app.h</FilePath></File>
            <File><FilePath>startup_mcu.s</FilePath></File>
            <File><FilePath>other.c</FilePath><FileOption><CommonProperty>
              <IncludeInBuild>0</IncludeInBuild></CommonProperty></FileOption></File>
          </Files></Group><Group><GroupOption><CommonProperty>
            <IncludeInBuild>0</IncludeInBuild></CommonProperty></GroupOption>
            <Files><File><FilePath>another.c</FilePath></File></Files>
          </Group></Groups></Target></Targets></Project>""", encoding="utf-8")
        sources = source_inputs(self.project, "App")
        self.assertEqual(sources, [self.root / "app/main.c", self.root / "startup_mcu.s"])
        with self.assertRaisesRegex(BatchError, "目标缺失"):
            source_inputs(self.project, "Missing")
        commands = [{"file": path, "directory": str(self.root)} for path in
                    ("app/main.c", "cmake/sources/startup_mcu_gcc.S", "cmake/gcc_runtime_compat.c")]
        check_sources(sources, commands)
        for bad in (commands[1:], commands + [commands[0]], [{**commands[0], "file": "test/main.c"}, *commands[1:]]):
            with self.assertRaises(BatchError):
                check_sources(sources, bad)

    def test_port_requires_expected_cpu_and_header(self):
        sources = [self.root / "FreeRTOS/portable/RVDS/ARM_CM4F/port.c"]
        correct = "portable/GCC/ARM_CM4F"
        commands = [{"file": "FreeRTOS/" + correct + "/port.c", "directory": str(self.root)},
                    {"file": "cmake/gcc_runtime_compat.c", "directory": str(self.root)}]
        with self.assertRaisesRegex(BatchError, "移植层"):
            check_sources(sources, commands, correct)
        port = self.root / "FreeRTOS" / correct
        port.mkdir(parents=True)
        (port / "portmacro.h").touch()
        check_sources(sources, commands, correct)
        with self.assertRaisesRegex(BatchError, "移植层"):
            check_sources(sources, commands, "portable/GCC/ARM_CM3")

    def test_both_banks_must_be_enabled_and_match_hardware(self):
        preset = devices.lookup("STM32F407VETx")
        target = ET.fromstring("""<Target><TargetOption><TargetCommonOption><Device>STM32F407VETx</Device>
            </TargetCommonOption></TargetOption><ArmAdsMisc><Im1Chk>1</Im1Chk><Im2Chk>1</Im2Chk>
            <hadIRAM2>1</hadIRAM2><NoZi5>0</NoZi5><OnChipMemories>
            <OCR_RVCT9><StartAddress>0x20000000</StartAddress><Size>0x1C000</Size></OCR_RVCT9>
            <OCR_RVCT10><StartAddress>0x2001C000</StartAddress><Size>0x4000</Size></OCR_RVCT10>
            </OnChipMemories></ArmAdsMisc><LDads><ScatterFile/></LDads></Target>""")
        self.assertEqual(contiguous_sram(target, preset), (0x20000000, 0x20000))
        self.assertEqual(target_regions(target), [{"kind": "ram", "origin": 0x20000000, "length": 0x20000}])
        for key, value in (("Im2Chk", "0"), ("hadIRAM2", "0"), ("NoZi5", "1"), ("ScatterFile", "app.sct"),
                           ("OCR_RVCT10/StartAddress", "0x10000000"), ("OCR_RVCT10/Size", "0x3000")):
            with self.subTest(key=key):
                node = target.find(".//" + key)
                original, node.text = node.text, value
                self.assertIsNone(contiguous_sram(target, preset))
                node.text = original

    def test_ethernet_layout_needs_paired_addresses_and_sections(self):
        preset = devices.lookup("STM32H743IITx")
        driver = self.root / "ethernetif.c"
        text = """__attribute__((at(0x30040000))) Desc DMARxDscrTab[4];
        __attribute__((at(0x30040100))) Desc DMATxDscrTab[4];
        __attribute__((at(0x30040200))) extern unsigned char memp_memory_RX_POOL_base[];
        Desc DMARxDscrTab[4] __attribute__((section(".RxDecripSection")));
        Desc DMATxDscrTab[4] __attribute__((section(".TxDecripSection")));
        __attribute__((section(".Rx_PoolSection"))) extern unsigned char memp_memory_RX_POOL_base[];"""
        driver.write_text(text)
        region = ethernet_dma(preset, [driver], generating=True)
        self.assertEqual(region["symbols"]["DMATxDscrTab"], 0x30040100)
        self.assertEqual(region["length"], 0x8000)
        sections = "\n".join(ethernet_sections(region))
        self.assertIn(".ethernet_dma (NOLOAD)", sections)
        self.assertIn("KEEP(*(.Rx_PoolSection))", sections)
        self.assertIsNone(ethernet_dma(devices.lookup("STM32F407VETx"), [driver]))
        for bad in (text * 2, text.replace("0x30040000", "0x20000000"),
                    text.replace(".Rx_PoolSection", ".other"), text.replace("Desc DMARxDscrTab[4];",
                    "Desc DMARxDscrTab[4] = {0};"), "//" + text):
            driver.write_text(bad)
            with self.assertRaisesRegex(ValueError, "DMA"):
                ethernet_dma(preset, [driver], generating=True)
        driver.write_text("/* " + text + " */\n")
        self.assertIsNone(ethernet_dma(preset, [driver], generating=True))

    def test_transcode_only_referenced_unique_utf16_header(self):
        parser = KeilProjectToCMake(str(self.project))
        source = self.root / "main.c"
        source.write_text('#include "font.h"\n')
        parser.source_files = [str(source)]
        parser._add_include_path(str(self.root))
        font = self.root / "font.h"
        original = "/* 字模 */\n#define W 8\n"
        font.write_bytes(original.encode("utf-16"))
        (self.root / "unused.h").write_bytes(b"\xff\xfe\x01")
        out = self.root / "out"
        parser._generate_legacy_stdint_compat_headers(str(out))
        relative = "cmake/compat-includes/font.h"
        self.assertEqual((out / relative).read_text(encoding="utf-8"), original)
        self.assertEqual(font.read_bytes(), original.encode("utf-16"))
        conflicting = self.root / "bsp/font.h"
        conflicting.parent.mkdir()
        conflicting.write_text("/* different board */\n")
        parser = KeilProjectToCMake(str(self.project))
        parser.source_files = [str(source)]
        parser.header_files = [str(font), str(conflicting)]
        parser._generate_legacy_stdint_compat_headers(str(self.root / "other"))
        self.assertFalse((self.root / "other" / relative).exists())

    def test_case_correction_needs_a_unique_directory(self):
        parser = KeilProjectToCMake(str(self.project))
        good = self.root / "drivers/net"
        good.mkdir(parents=True)
        original = self.root / "Drivers/NET"
        if original.exists():
            self.skipTest("文件系统忽略大小写")
        self.assertEqual(parser._stage_gcc_include_directory(original, str(self.root / "out")), str(good))
        (self.root / "DRIVERS/net").mkdir(parents=True)
        self.assertEqual(parser._stage_gcc_include_directory(original, str(self.root / "out")), str(original))
