"""Independent device expectations and portable CMSIS-Pack fixtures."""
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

import devices
from devices import nuvoton, wch
from devices.holtek import startup as holtek_startup
from devices.nuvoton import M55_MAIN, m2351_linker, m2351_startup, m55m1_linker
from devices.pdsc import profiles
from devices.same70 import flash_layout, startup as same70_startup
from firmware_validation import target_regions
from keil_to_cmake import GenerationOptions, KeilProjectToCMake
from tools.check_device_matrix import cases, fixture
from tools.check_device_presets import CASES, ROOT, expected_regions, minimal_project


PACK = """<package><vendor>Acme</vendor><name>Test_DFP</name>
<releases><release version="2.0.0"/></releases>
<devices><family Dfamily="F">
  <processor Dcore="Cortex-M4" Dfpu="NO_FPU"/>
  <compile header="Device/Include/acme.h" define="FAMILY,USE_HAL_DRIVER"/>
  <memory id="IROM1" default="1" startup="1" start="0x08000000" size="0x10000"/>
  <memory id="IRAM1" default="1" start="0x20000000" size="0x1000"/>
  <subFamily DsubFamily="AB"><processor Dfpu="SP_FPU"/>
    <device Dname="DeviceA"><memory id="IRAM1" size="0x2000"/>
      <variant Dvariant="STM32F407ZG"><compile define="BOARD"/>
        <memory id="IROM1" size="0x8000"/></variant>
    </device>
  </subFamily>
</family></devices></package>"""


class CatalogTests(unittest.TestCase):
    def test_sources_and_aliases_are_resolvable(self):
        data = json.loads((ROOT / "devices/catalog.json").read_text(encoding="utf-8"))
        lock = json.loads((ROOT / "tools/device_sources.json").read_text(encoding="utf-8"))
        for name, spec in data["sources"].items():
            self.assertEqual(spec, {k: v for k, v in lock[name].items() if k != "inputs"})
            for entry in lock[name]["inputs"]:
                self.assertRegex(entry["sha256"], r"^[0-9a-f]{64}$")
                self.assertTrue(entry["url"].startswith("https://"))
        names = [model.upper() for p in data["profiles"] for model in p["models"]]
        self.assertEqual(len(names), len(set(names)))
        self.assertGreaterEqual(len(names), 8461)
        self.assertFalse(set(names).intersection(data["aliases"]))
        self.assertLessEqual({n.upper() for n in data["aliases"].values()}, set(names))
        for alias, expected in data["aliases"].items():
            self.assertEqual(devices.lookup(alias).model, expected, alias)

    def test_matrix_has_one_case_per_model_and_processor(self):
        data = json.loads((ROOT / "devices/catalog.json").read_text(encoding="utf-8"))
        rows = list(cases(data))
        keys = {(c["device"], c["processor"]) for c in rows}
        self.assertEqual(len(keys), len(rows))
        self.assertEqual(len(rows), sum(len(p["models"]) * len(p["cores"]) for p in data["profiles"]))
        self.assertEqual({c["mode"] for c in rows}, {"device", "processor", "project"})
        for case in rows:
            flash, ram = case["regions"]
            self.assertTrue(flash["origin"] + flash["length"] <= ram["origin"] or
                            ram["origin"] + ram["length"] <= flash["origin"], case["device"])
            self.assertEqual("<Cpu>" in fixture(case), case["mode"] == "project")
            self.assertEqual("<Pname>" in fixture(case), bool(case["processor"]))

    def test_variant_memory_requires_consensus(self):
        xml = """<package><devices><family><processor Dcore="Cortex-M3"/>
          <device Dname="TD"><variant Dvariant="TDA"><memory id="IRAM1" start="0x20000000"
          size="0x2000" default="1"/></variant><variant Dvariant="TDB">
          <memory id="IRAM1" start="0x20000000" size="0x2000" default="1"/></variant></device>
          </family></devices></package>"""
        self.assertEqual(dict(profiles(ET.fromstring(xml)))["TD"][0]["memory"][0]["basis"], "variants")
        changed = xml.replace('size="0x2000"', 'size="0x1000"', 1)
        self.assertEqual(dict(profiles(ET.fromstring(changed)))["TD"][0]["memory"], [])
        self.assertEqual(devices.lookup("GD32F190R6").region("ram")["basis"], "single-iram")

    def test_exact_alias_and_out_of_scope_devices(self):
        self.assertEqual(devices.lookup(" STM32F103c8 ").match, "exact")
        self.assertEqual(devices.lookup("-gd32f303rct6").model, "GD32F303RC")
        self.assertEqual(devices.lookup("Nrf52832-QFAB").model, "nRF52832_xxAB")
        self.assertNotIn("N32G455", devices.lookup("N32G457QEL7").core["defines"])
        for model in ("", "STM32", "STM32F103C8Z9", "CH32V203C8T6", "NRF52832_XXAZ", "unknown"):
            with self.subTest(model=model):
                self.assertIsNone(devices.lookup(model))

    def test_densities_need_a_unique_selection(self):
        for defines in ((), ("NRF52832_XXAA", "NRF52832_XXAB")):
            p = devices.lookup("nRF52832", defines=defines)
            self.assertEqual(p.layout, "density")
            self.assertIsNone(p.region("flash"))
        p = devices.lookup("nRF52832", defines={"NRF52832_XXAB"})
        self.assertEqual((p.match, p.region("flash")["size"]), ("define", 256 * 1024))
        self.assertEqual(devices.lookup("nRF52840").region("flash")["size"], 1 << 20)

    def test_multiple_cores_and_special_layouts(self):
        self.assertFalse(devices.lookup("STM32H745ZIT6").core)
        for hints in ({"processor": "CM4"}, {"cpu": "Cortex-M4"}, {"defines": {"CORE_CM4"}}):
            p = devices.lookup("STM32H745ZIT6", **hints)
            self.assertEqual(p.core["cpu"], "Cortex-M4")
            self.assertNotIn("CORE_CM7", p.core["defines"])
            self.assertIsNone(p.region("ram"))
        self.assertEqual(devices.lookup("STM32H745ZIT6:CM7").core["cpu"], "Cortex-M7")
        for model, layout in [("STM32H563ZIT6", "trustzone"), ("MIMXRT1062DVL6A", "external"),
                              ("ATSAME70Q21B", "tcm"), ("GD32H759IM", "example")]:
            p = devices.lookup(model)
            self.assertEqual(p.layout, layout)
            self.assertTrue(devices.layout_reason(p, ()))
            self.assertIsNone(p.region("ram"))

    def test_pack_inheritance_and_processor_scope(self):
        items = dict(profiles(ET.fromstring(PACK)))
        variant, = items["STM32F407ZG"]
        self.assertEqual(variant["defines"], ["FAMILY", "BOARD"])
        self.assertEqual((variant["header"], variant["fpu"]), ("acme.h", "single"))
        self.assertEqual([r["size"] for r in variant["memory"]], [0x8000, 0x2000])
        self.assertEqual(items["DeviceA"][0]["memory"][0]["size"], 0x10000)
        multi = ET.fromstring("""<package><devices><family>
        <processor Dcore="Cortex-M7" Dfpu="DP_FPU" Pname="Big"/>
        <processor Dcore="Cortex-M0+" Pname="Small"/>
        <compile Pname="Big" define="CORE_7"/>
        <memory Pname="Small" id="IRAM1" start="0" size="0x1000"/>
        <device Dname="Test"/></family></devices></package>""")
        big, small = dict(profiles(multi))["Test"]
        self.assertEqual((big["fpu"], big["defines"], big["memory"]), ("double", ["CORE_7"], []))
        self.assertNotIn("defines", small)
        self.assertEqual(len(small["memory"]), 1)


class ConverterTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.pack_root = self.root / "pack"
        self.pack = self.pack_root / "Acme/Test_DFP/2.0.0"
        self.pack.mkdir(parents=True)
        self.project = self.root / "app.uvprojx"
        (self.root / "main.c").write_text("int main(void) {return 0;}\n", encoding="utf-8")
        env = patch.dict(os.environ, CMSIS_PACK_ROOT=str(self.pack_root))
        env.start()
        self.addCleanup(env.stop)

    def parse(self, device="STM32F407ZG", common="", options="", rte=""):
        xml = minimal_project(device, common, options).replace("</Project>", rte + "</Project>")
        self.project.write_text(xml, encoding="utf-8")
        with patch("keil_to_cmake.get_keil_mdk_info", return_value=None):
            project = KeilProjectToCMake(str(self.project), str(self.root / "no-mdk"))
        self.assertTrue(project.parse(), project.last_error)
        return project

    def test_all_reference_devices(self):
        vendors = set()
        with CASES.open(encoding="utf-8") as cases:
            rows = list(csv.DictReader(cases))
        self.assertGreaterEqual(len(rows), 60)
        for row in rows:
            with self.subTest(device=row["device"]):
                p = self.parse(row["device"])
                vendors.add(p.vendor)
                self.assertEqual(p.cpu, "Cortex-" + row["cpu"])
                self.assertEqual(p.device_preset.core["fpu"], row["fpu"])
                self.assertIn(row["define"], p._effective_defines("gcc"))
                self.assertIn("-mfloat-abi=" + ("soft" if row["fpu"] == "none" else "hard"), p._gcc_cpu_options())
                for region in expected_regions(row):
                    kind = region["kind"]
                    self.assertEqual(getattr(p, kind + "_origin"), region["origin"])
                    self.assertEqual(getattr(p, kind + "_length"), region["length"])
        self.assertEqual(len(vendors), 16)

    def test_multicore_defaults_require_complete_core_partition(self):
        p = self.parse("STM32H745ZIT6:CM4")
        self.assertEqual((p.cpu, p.flash_origin, p.ram_origin, p.ram_length),
                         ("Cortex-M4", 0x08100000, 0x10000000, 288 * 1024))
        self.assertFalse(p._matches_linker_device(Path("STM32H745xx_flash_CM7.ld")))
        p = self.parse("STM32H745ZIT6", "<Pname>CM7</Pname>")
        self.assertEqual((p.cpu, p.flash_origin, p.ram_origin), ("Cortex-M7", 0x08000000, 0x24000000))
        p = self.parse("STM32H745ZIT6:CM4", "<Cpu>IROM(0x8102000,0xfe000)</Cpu>")
        self.assertIsNone(p.ram_length)
        self.assertIn("IRAM", p._preset_review)
        p = self.parse("STM32H745ZIT6")
        self.assertFalse(p.device_preset.core)
        with self.assertRaisesRegex(ValueError, "Pname"):
            p._write_gcc_cmake_content(None, str(self.root), GenerationOptions(compiler="gcc"))

    def test_core_extensions_and_partitions(self):
        p = self.parse("nRF5340", options="<Cads><VariousControls><Define>NRF_NETWORK</Define></VariousControls></Cads>")
        self.assertEqual(p.device_preset.core["name"], "Network")
        self.assertIn("-mcpu=cortex-m33+nodsp", p._gcc_cpu_options())
        self.assertIn("-mfloat-abi=soft", p._gcc_cpu_options())
        self.assertIsNone(p.flash_length)
        p = self.parse("nRF5340:Application")
        self.assertIn("-mfloat-abi=hard", p._gcc_cpu_options())
        self.assertIsNone(p.ram_length)
        self.assertFalse(devices.lookup("nRF5340", cpu="Cortex-M33").core)
        p = self.parse("M55M1H2LJAE")
        self.assertIn("-mcpu=cortex-m55", p._gcc_cpu_options())
        self.assertEqual(p.device_preset.core["mve"], "FP_MVE")
        self.assertEqual(self.parse("M471R1E6AE").device_preset.core["fpu"], "single")

    def test_excluded_group_and_nordic_flash_only_target(self):
        excluded = """<Group><GroupOption><CommonProperty><IncludeInBuild>0</IncludeInBuild>
          </CommonProperty></GroupOption><Files><File><FileName>main.c</FileName><FilePath>CM4/main.c</FilePath>
          <FileType>1</FileType></File></Files></Group>"""
        flash = r"""<Target><TargetName>flash_mbr</TargetName><TargetOption><TargetCommonOption>
          <OutputDirectory>..\components\softdevice\mbr\hex\</OutputDirectory>
          <OutputName>mbr.hex</OutputName></TargetCommonOption></TargetOption></Target>"""
        xml = minimal_project("nRF52840").replace("<Groups>", "<Groups>" + excluded)
        self.project.write_text(xml.replace("<Targets>", "<Targets>" + flash), encoding="utf-8")
        p = KeilProjectToCMake(str(self.project))
        self.assertTrue(p.parse(), p.last_error)
        self.assertEqual(p.target_name, "Preset")
        self.assertEqual([Path(s) for s in p.source_files], [self.root / "main.c"])
        blocked = KeilProjectToCMake(str(self.project), target_name="flash_mbr")
        self.assertFalse(blocked.parse())
        self.assertIn("HEX", blocked.last_error)

    def test_ram_only_gnu_script_is_not_valid_for_trustzone_flash_project(self):
        p = self.parse("STM32U575ZITx", "<Cpu>IROM(0x8000000,0x200000) IRAM(0x20000000,0x30000)</Cpu>")
        script = self.root / "STM32U575xx_RAM_s.ld"
        script.write_text("MEMORY {\n RAM (rx) : ORIGIN = 0x30000000, LENGTH = 256K - 512\n}\nSECTIONS {}\n")
        self.assertIsNone(p._guess_gcc_linker_script())

    def test_other_board_cannot_supply_missing_application_partitions(self):
        script = self.root / "another-board" / "app.ld"
        script.parent.mkdir()
        script.write_text("MEMORY {\n FLASH (rx) : ORIGIN = 0, LENGTH = 128K\n"
                          " RAM (rw) : ORIGIN = 0x20000000, LENGTH = 32K\n}\nSECTIONS {}\n")
        for name in ("nRF5340:Network", "LPC55S69:cm33_core1", "MIMXRT1062DVL6A",
                     "M2351KIAAE", "ATSAME70Q21B", "GD32H759IM", "MSPM33C3219",
                     "CY8C4588AZI-H675:Cortex-M0p", "STM32H563ZIT6"):
            with self.subTest(device=name):
                p = self.parse(name)
                self.assertTrue(p.device_preset.core)
                self.assertIsNone(p._guess_gcc_linker_script())
        options = "<Cads><VariousControls><Define>SOFTDEVICE_PRESENT</Define></VariousControls></Cads>"
        p = self.parse("nRF52840", options=options)
        self.assertIsNone(p._guess_gcc_linker_script())
        with self.assertRaisesRegex(FileNotFoundError, "IROM、IRAM"):
            p._write_gcc_cmake_content(None, str(self.root), GenerationOptions(compiler="gcc"))

    def test_automatic_partition_match_and_explicit_linker(self):
        script = self.root / "app.ld"
        flash = "FLASH (rx) : ORIGIN = 0x4EC00, LENGTH = 0x4EC00"
        ram = "RAM (rw) : ORIGIN = 0x20020000, LENGTH = 128K"
        cpu = "<Cpu>IROM(0x4ec00,0x4ec00) IRAM(0x20020000,0x20000)</Cpu>"
        name = "LPC55S69:cm33_core1"
        p = self.parse(name, cpu)
        for region in (flash, ram, flash + "\n" + ram.replace("128K", "64K"),
                       flash + "\n" + ram.replace("128K", "128K - 64")):
            with self.subTest(region=region):
                script.write_text(f"MEMORY {{\n{region}\n}}\nSECTIONS {{}}\n")
                self.assertIsNone(p._guess_gcc_linker_script())
        script.write_text(f"MEMORY {{\n{flash}\n{ram}\n}}\nSECTIONS {{}}\n")
        self.assertEqual(p._guess_gcc_linker_script(), str(script))
        partial = self.parse(name, "<Cpu>IROM(0x4ec00,0x4ec00)</Cpu>")
        self.assertIsNone(partial._guess_gcc_linker_script())
        explicit = self.parse(name, options="<LDads><ScatterFile>app.ld</ScatterFile></LDads>")
        self.assertEqual(explicit._guess_gcc_linker_script(), str(script))

    def test_inferred_regions_also_filter_automatic_linker_candidates(self):
        p = self.parse("STM32F103C8T6")
        script = self.root / "app.ld"
        flash = "FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 64K"
        ram = "RAM (rw) : ORIGIN = 0x20000000, LENGTH = 20K"
        for region in (flash, flash + "\n" + ram.replace("20K", "128K"),
                       flash.replace("08000000", "08010000") + "\n" + ram):
            with self.subTest(region=region):
                script.write_text(f"MEMORY {{\n{region}\n}}\nSECTIONS {{}}\n")
                self.assertIsNone(p._guess_gcc_linker_script())
        script.write_text(f"MEMORY {{\n{flash}\n{ram}\n}}\nSECTIONS {{}}\n")
        self.assertEqual(p._guess_gcc_linker_script(), str(script))
        # 工程指定 IROM，RAM 仍来自器件资料。
        partial = self.parse("STM32F103C8T6", "<Cpu>IROM(0x08000000,0x10000)</Cpu>")
        script.write_text(f"MEMORY {{\n{flash}\n{ram.replace('20K', '128K')}\n}}\nSECTIONS {{}}\n")
        self.assertIsNone(partial._guess_gcc_linker_script())

    def test_load_headers_fit_the_partition_even_with_64k_linker_pages(self):
        for name, common, page in [
            ("XMC1100-Q040x0016", "", 4096),
            ("XMC5100-F64K576AA:Cortex-M4", "<Cpu>IROM(0x10048000,0x48000) IRAM(0x8008000,0x8000)</Cpu>", 4096),
            ("LPC55S69:cm33_core1", "<Cpu>IROM(0x4ec00,0x4ec00) IRAM(0x20020000,0x20000)</Cpu>", 1024),
            ("STM32F103C8", "", None),
        ]:
            with self.subTest(device=name):
                p = self.parse(name, common)
                out = self.root / name.split(":")[0]
                options = GenerationOptions(compiler="gcc", generator="Ninja")
                self.assertTrue(p.generate_cmake(str(out), generation_options=options), p.last_error)
                text = (out / "CMakeLists.txt").read_text(encoding="utf-8")
                if page:
                    self.assertIn(f"-Wl,-z,max-page-size={page}\n", text)
                else:
                    self.assertNotIn("max-page-size", text)

    def test_keil_overrides_and_empty_tags(self):
        common = "<Cpu>IROM(0x08000000,0x100000) IRAM(0x20000000-0x2001ffff)</Cpu>"
        nodes = """<OnChipMemories>
          <IRAM><StartAddress>0x20000400</StartAddress><Size>0x1000</Size></IRAM>
          <IROM><StartAddress/><Size/></IROM>
          <OCR_RVCT4><StartAddress>0x08010000</StartAddress><Size>0x20000</Size></OCR_RVCT4>
          <OCR_RVCT9><StartAddress>0x20001000</StartAddress><Size>0x4000</Size></OCR_RVCT9>
        </OnChipMemories>"""
        p = self.parse(common=common, options=nodes)
        self.assertEqual((p.flash_origin, p.flash_length), (0x08010000, 0x20000))
        self.assertEqual((p.ram_origin, p.ram_length), (0x20001000, 0x4000))
        p = self.parse(common=common, options=nodes.replace("OCR_RVCT", "disabled"))
        self.assertEqual((p.flash_origin, p.flash_length), (0x08000000, 0x100000))
        self.assertEqual((p.ram_origin, p.ram_length), (0x20000400, 0x1000))
        regions = target_regions(ET.parse(self.project).find(".//Target"))
        self.assertEqual({m["kind"]: (m["origin"], m["length"]) for m in regions},
                         {"flash": (p.flash_origin, p.flash_length), "ram": (p.ram_origin, p.ram_length)})

    def test_project_cpu_and_float_settings(self):
        p = self.parse(common='<Cpu>CPUTYPE("Cortex-M3")</Cpu>')
        self.assertEqual(p.cpu, "Cortex-M3")
        self.assertTrue(p._preset_cpu_conflict)
        self.assertIsNone(p.flash_origin)
        self.assertTrue(any("沿用工程配置" in w for w in p.warnings))
        p = self.parse(common='<Cpu>FPU2</Cpu>', options="<RvdsVP>0</RvdsVP>")
        self.assertIn("-mfloat-abi=soft", p._gcc_cpu_options())
        self.assertFalse(any(s.startswith("-mfpu=") for s in p._gcc_cpu_options()))
        p = self.parse("STM32H743VIT6", "<Cpu>FPU3(DFPU)</Cpu>")
        self.assertIn("-mfpu=fpv5-d16", p._gcc_cpu_options())
        p = self.parse("STM32F103RB", options="<RvdsVP>2</RvdsVP>")
        self.assertIn("-mfloat-abi=soft", p._gcc_cpu_options())
        self.assertNotIn("-mfloat-abi=hard", p._gcc_cpu_options())

    def test_macro_selection_reserved_regions_and_report(self):
        def controls(value, undef=""):
            return f"""<Cads><VariousControls><Define>{value}</Define>
              <Undefine>{undef}</Undefine></VariousControls></Cads>"""
        for macro in ("BOOTLOADER", "SOFTDEVICE_PRESENT", "MBR_PRESENT", "S132", "USE_TRUSTZONE"):
            p = self.parse("nRF52840", options=controls(macro))
            self.assertIsNone(p.flash_length)
            self.assertTrue(p._preset_review)
        p = self.parse(options="<LDads><ScatterFile>user.sct</ScatterFile></LDads>")
        self.assertIsNone(p.ram_length)
        p = self.parse("nRF52832", options=controls("NRF52832_XXAB"))
        self.assertEqual(p.flash_length, 256 * 1024)
        p = self.parse("STM32F103C8T6", options=controls("STM32F10X_HD,BOARD=3", "STM32F103C8T6"))
        out = self.root / "out"
        options = GenerationOptions(compiler="gcc", generator="Ninja")
        self.assertTrue(p.generate_cmake(str(out), generation_options=options), p.last_error)
        info = json.loads((out / "conversion-report.json").read_text(encoding="utf-8"))["device_preset"]
        self.assertEqual(info["match"], "alias")
        self.assertEqual(info["source"], "Keil.STM32F1xx_DFP")
        self.assertIn("flash", info["applied"])
        self.assertEqual(info["target_memory"]["ram"], {"start": 0x20000000, "size": 20480})
        self.assertIn("-mcpu=cortex-m3", info["cpu_options"])
        self.assertIn("BOARD=3", info["effective_defines"])
        self.assertNotIn("STM32F10X_MD", info["effective_defines"])
        self.assertNotIn("STM32F103C8T6", info["effective_defines"])

    def test_selected_pack_only_and_invalid_pack_fallback(self):
        pdsc = self.pack / "Acme.Test_DFP.pdsc"
        pdsc.write_text(PACK, encoding="utf-8")
        selected = "<PackID>Acme.Test_DFP.2.0.0</PackID>"
        p = self.parse(common=selected)
        self.assertEqual((p.device_preset.match, p.flash_length, p.ram_length), ("pack", 0x8000, 0x2000))
        self.assertIn("BOARD", p._effective_defines("gcc"))
        self.assertEqual(self.parse(common=selected.replace("2.0.0", "2.0.1")).flash_length, 1 << 20)
        pdsc.write_text(PACK.replace("2.0.0", "2.0.1"), encoding="utf-8")
        p = self.parse(common=selected)
        self.assertEqual(p.flash_length, 1 << 20)
        self.assertTrue(any("PDSC" in w for w in p.warnings))
        self.assertIsNone(devices.pack_file(self.pack, "../etc"))
        self.assertIsNone(devices.pack_directory("Acme.Test_DFP.../dir", [self.pack_root]))

    def test_rte_instance_categories_and_bundle(self):
        rte = self.root / "RTE"
        rte.mkdir()
        for name in ("board.c", "startup.s", "skip.c"):
            (rte / name).touch()
        for name in ("led.c", "other.c", "Board_LED.h"):
            (self.pack / name).touch()
        (self.pack / "Acme.Test_DFP.pdsc").write_text("""<package><components>
          <bundle Cclass="Support" Cbundle="Selected"><component Cgroup="LED">
            <files><file category="sourceC" name="led.c"/></files></component></bundle>
          <bundle Cclass="Support" Cbundle="Other"><component Cgroup="LED">
            <files><file category="sourceC" name="other.c"/></files></component></bundle>
          </components><apis><api Cclass="Support" Cgroup="LED"><files>
            <file category="header" name="Board_LED.h"/></files></api></apis></package>""", encoding="utf-8")
        package = '<package vendor="Acme" name="Test_DFP" version="2.0.0"/>'
        p = self.parse(rte=f"""<RTE><files>
          <file category="sourceC"><instance>RTE/board.c</instance></file>
          <file category="sourceAsm"><instance>RTE/startup.s</instance></file>
          <file category="source"><instance removed="1">RTE/skip.c</instance></file>
          </files><components><component Cclass="Support" Cbundle="Selected" Cgroup="LED">
          {package}</component></components>
          <apis><api Cclass="Support" Cgroup="LED">{package}</api></apis></RTE>""")
        self.assertEqual({Path(s).name for s in p.source_files}, {"main.c", "board.c", "startup.s", "led.c"})
        self.assertIn(str(self.pack), p.include_paths)
        self.assertEqual(p._project_content_root(), self.root)

    def test_linker_device_capacity_and_application_partition(self):
        p = self.parse("nRF52832_xxAA")
        self.assertFalse(p._matches_linker_device(Path("nrf52832_xxab.ld")))
        self.assertTrue(p._matches_linker_device(Path("nrf52832_xxaa.ld")))
        p = self.parse("STM32F103C8T6", "<Cpu>IROM(0x08004000,0xc000)</Cpu>")
        self.assertFalse(p._matches_linker_device(Path("STM32F103xE_FLASH.ld")))
        self.assertFalse(p._matches_linker_device(Path("STM32F407xG_FLASH.ld")))
        script = self.root / "STM32F103x8_FLASH.ld"
        script.write_text("MEMORY {\nFLASH(rx): ORIGIN=0x08000000, LENGTH=64K\n}\nSECTIONS {}\n")
        self.assertIsNone(p._guess_gcc_linker_script())
        script.write_text("MEMORY {\n FLASH (rx) : ORIGIN = 0x08004000, LENGTH = 48K\n}\nSECTIONS {}\n")
        self.assertEqual(p._guess_gcc_linker_script(), str(script))

    def test_alignment_fix_is_confined_to_generated_copy(self):
        for device, name, source in [
            ("AT32F415RCT7", "AT32F415xC_FLASH.ld", "_estack = ORIGIN(RAM) + LENGTH(RAM) - 4;"),
            ("STM32F103RB", "STM32F103XB_FLASH.ld", "_estack = 0x20004FFF;"),
        ]:
            p = self.parse(device)
            ld = self.root / name
            ld.write_text(source)
            copy = Path(p._prepare_gcc_linker_script(str(ld), str(self.root / "out")))
            self.assertEqual(ld.read_text(), source)
            self.assertRegex(copy.read_text(), "0x20004FF8|& ~7;")

    def test_case_sensitive_aliases_are_unique(self):
        p = self.parse()
        header = self.root / "chip.h"
        header.touch()
        p._add_include_path(str(self.root))
        out = self.root / "out"
        p._add_case_aliases(str(out), [str(header)], {"CHIP.h"})
        alias = out / "cmake/includes/case/CHIP.h"
        if (self.root / "CHIP.h").is_file():
            self.assertFalse(alias.exists())
        else:
            self.assertEqual(alias.read_text(), "#include <chip.h>\n")

    def test_xmc_requires_a_matching_pack_pair(self):
        root = self.pack_root / "Infineon/XMC1000_DFP/2.12.0/Device/XMC1100_series/Source"
        for sub in ("ARM", "GCC"):
            (root / sub).mkdir(parents=True)
        for path in (root / "GCC/XMC1100x0064.ld", root / "GCC/startup_XMC1100.S"):
            path.touch()
        for name in ("startup_XMC1100.s", "XMC1100x0064_ac5.sct"):
            (root / "ARM" / name).write_text(name)
            (self.root / name).write_text(name)
        p = self.parse("XMC1100-Q024x0064", "<PackID>Infineon.XMC1000_DFP.2.12.0</PackID>",
                       "<LDads><ScatterFile>XMC1100x0064_ac5.sct</ScatterFile></LDads>")
        p.source_files.append(str(self.root / "startup_XMC1100.s"))
        original, startup, script = p._xmc1100_gcc_pair()
        self.assertEqual(startup, root / "GCC/startup_XMC1100.S")
        self.assertEqual(script, root / "GCC/XMC1100x0064.ld")
        original.write_text("custom")
        with self.assertRaises(ValueError):
            p._xmc1100_gcc_pair()


class StartupTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()

    def test_m2351_requires_matching_vectors_and_keeps_heap_and_stack(self):
        arm = """.equ Stack_Size, 0x1000
.equ Heap_Size, 0x2800
__Vectors:
.word __initial_sp
.word Reset_Handler
""" + ".word DEFAULT_IRQHandler\n" * 116 + """
Reset_Handler:
 LDR R0, =SystemInit
 BLX R0
 LDR R0, =__main
 BX R0
// end
"""
        gnu = (arm.replace(".word ", ".long ").replace("__initial_sp", "__StackTop")
               .replace("DEFAULT_IRQHandler", "Default_Handler").replace("0x1000", "0x800")
               .replace("0x2800", "0x100").replace("__main", "_start"))
        adapted = m2351_startup(arm, gnu)
        self.assertIn("Heap_Size, 0x2800", adapted)
        self.assertIn("Stack_Size, 0x1000", adapted)
        self.assertIn("_start", adapted)
        with self.assertRaisesRegex(ValueError, "向量"):
            m2351_startup(arm, gnu.replace("Default_Handler", "Wrong_Handler", 1))
        with self.assertRaisesRegex(ValueError, "复位"):
            m2351_startup(arm.replace("SystemInit", "CustomSetup"), gnu)

    def test_wch_variant_needs_unique_startup_and_matching_sdk_guard(self):
        header = self.root / "ch32f20x.h"
        start = self.root / "startup_ch32f20x_d8c.s"
        start.touch()
        other = self.root / "startup_ch32f20x_D6.s"
        other.touch()

        def infer(explicit=(), sources=(start,), model="CH32F203C8"):
            return wch.startup_variant(model, sources, [self.root], set(explicit))

        header.write_text("#define CH32F20x_D6\n")
        self.assertIsNone(infer()[0])
        header.write_text("#if " + " && ".join(f"!defined(CH32F20x_{part})"
                                               for part in ("D6", "D8", "D8C", "D8W")) + "\n#endif\n")
        self.assertIsNone(infer(explicit=["CH32F20x_D8"])[0])
        self.assertIsNone(infer(sources=[start, other])[0])
        self.assertEqual(infer()[0], "CH32F20x_D8C")
        self.assertIn("CH32F203C8", infer()[1])
        self.assertNotIn("核对型号", infer(model="CH32F207VC")[1])

    def test_nuvoton_m55_pair_is_bound_to_both_script_contents(self):
        scatter = self.root / "Keil/M55M1.scf"
        ld = self.root / "GCC/M55M1.ld"
        scatter.parent.mkdir()
        ld.parent.mkdir()
        scatter.write_bytes(b"flash\r\n")
        ld.write_bytes(b"paired\r\n")
        match = {("Keil", sha256(b"flash\n").hexdigest()): sha256(b"paired\n").hexdigest()}
        with patch.dict(nuvoton.M55_PAIRS, match):
            layout = nuvoton.m55m1_layout(scatter, *M55_MAIN)
            self.assertTrue(layout.flash_vectors)
            self.assertEqual(layout.linker, ld)
            ld.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "TCM"):
                nuvoton.m55m1_layout(scatter, *M55_MAIN)
        scatter.write_bytes(b"#define APROM_ISP_START 0x120000\n#define APROM_ISP_SIZE 0x20000\n")
        ld.write_bytes(b"FLASH (rx) : ORIGIN = 0x00120000, LENGTH = 0x50000\n")
        with self.assertRaisesRegex(ValueError, "APROM_ISP.*0x20000.*0x50000"):
            nuvoton.m55m1_layout(scatter, *M55_MAIN, ET.Element("Target"))

    def test_nuvoton_m55_custom_sizes_need_matching_template_and_selected_startup(self):
        scf = self.root / "Keil/M55M1.scf"
        scf.parent.mkdir()
        startup = self.root / "Source/startup_M55M1.c"
        ld = self.root / "Source/GCC/M55M1.ld"
        ld.parent.mkdir(parents=True)
        startup.touch()
        ld.write_bytes(b"__STACK_SIZE = STACK_SIZE;\n")
        xml = ET.fromstring("""<Target><Groups><Group><Files><File>
            <FilePath>../Source/startup_M55M1.c</FilePath>
            <FileOption><CommonProperty><IncludeInBuild>1</IncludeInBuild></CommonProperty></FileOption>
            </File></Files></Group></Groups></Target>""")
        canonical = "".join(f"#ifndef {name}\n#define {name:<16}0x00000800\n#endif\n"
                            for name in ("STACK_SIZE", "HEAP_SIZE"))
        custom = canonical.replace("0x00000800", "0x00002000", 1)
        with patch.object(nuvoton, "M55_BSP_SCF", sha256(canonical.encode()).hexdigest()), \
                patch.object(nuvoton, "M55_BSP_GNU", sha256(ld.read_bytes()).hexdigest()):
            scf.write_bytes(custom.encode())
            layout = nuvoton.m55m1_layout(scf, *M55_MAIN, xml)
            self.assertEqual((layout.stack, layout.heap), (8192, 2048))
            self.assertIn("STACK_SIZE = 0x2000;", layout.render())
            self.assertEqual(ld.read_bytes(), b"__STACK_SIZE = STACK_SIZE;\n")
            for bad in (custom + "change\n", custom.replace("0x00002000", "0x2001"),
                        custom.replace("0x00002000", "0x40000")):
                scf.write_bytes(bad.encode())
                with self.assertRaises(ValueError):
                    nuvoton.m55m1_layout(scf, *M55_MAIN, xml)
            scf.write_bytes(custom.encode())
            xml.find(".//IncludeInBuild").text = "0"
            with self.assertRaisesRegex(ValueError, "SCF"):
                nuvoton.m55m1_layout(scf, *M55_MAIN, xml)

    def test_nuvoton_scripts_reject_unconfirmed_regions(self):
        script = """MEMORY {
        FLASH (rx) : ORIGIN=0x0, LENGTH=0x80000
        RAM (rwx) : ORIGIN=0x20000000, LENGTH=0x18000
        }
        ENTRY(Reset_Handler)
        ASSERT(__StackLimit >= __HeapLimit, "overflow")"""
        ram = (0x20000000, 0x8000)
        result = m2351_linker(script, (0, 0x40000), ram)
        self.assertIn("LENGTH = 0x40000", result)
        self.assertIn("LENGTH = 0x8000", result)
        for rom in [(0, 0x100000), (0x40000, 0x40000)]:
            with self.assertRaises(ValueError):
                m2351_linker(script, rom, ram)
        with self.assertRaises(ValueError):
            m2351_linker(script.replace("0x80000", "0x80000 - 512"), (0, 0x40000), ram)
        with TemporaryDirectory() as temp:
            scatter = Path(temp) / "ARM/M55M1.scf"
            scatter.parent.mkdir()
            scatter.write_text("#define DTCM_START 0x20000000\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "TCM"):
                m55m1_linker(scatter, *M55_MAIN)
            with self.assertRaisesRegex(ValueError, "主区"):
                m55m1_linker(scatter, (0, 0x40000), ram)

    def test_holtek_selects_interrupts_and_keeps_boot_process(self):
        text = """USE_HT32_CHIP_SET EQU 1
HT32F52342_52 EQU 1
HT32_OTHER EQU 2
__Vectors
    DCD __initial_sp
    DCD Reset_Handler
    IF (USE_HT32_CHIP=HT32_OTHER)
    DCD Other_IRQHandler
    ELSE
    DCD GPIO_IRQHandler
    ENDIF
""" + "    DCD 0\n" * 45 + """Reset_Handler PROC
    BL BootProcess
    ENDP
BootProcess PROC
BP1 LDR r0, =0x20000000
    BNE BP1
    BX lr
    ENDP
"""
        vectors, code = holtek_startup(text)
        self.assertEqual(len(vectors), 48)
        self.assertEqual(vectors[2], "GPIO_IRQHandler")
        self.assertIn("BP1:", code)
        self.assertIn("    BNE BP1", code)
        with self.assertRaises(ValueError):
            holtek_startup(text.replace("EQU 1", "EQU 2", 1))
        with self.assertRaises(ValueError):
            holtek_startup(text.replace("BNE BP1", "UNKNOWN"))

    def test_sam_preserves_low_level_init_and_limits_memory(self):
        scatter = """LR_IROM1 0x400000 0x200000 {
        Vector_region 0x400000 +0 { startup_sam.o (vectors, +First) } ROM +0 { .ANY (+RO) }
        RW_IRAM1 0x20400000 0x5D000 { .ANY (+RW +ZI) }
        ARM_LIB_HEAP +0 ALIGN 8 EMPTY 0x1000 { } ARM_LIB_STACK +0 EMPTY 0x2000 { }
        SDRAM 0x70000000 0x200000 { .ANY (sdram_region) } }"""
        layout = flash_layout(scatter, 0x400000, 0x200000, 0x20400000, 0x60000)
        self.assertEqual((layout.stack, layout.heap), (8192, 4096))
        with self.assertRaises(ValueError):
            flash_layout(scatter, 0, 0x200000, 0x20400000, 0x60000)
        result = same70_startup("""#include "same70.h"
extern void __main(void);
__INLINE void Reset_Handler(void);
#pragma arm section rodata = "vectors"
const intvec_elem __vector_table[] = { &Image$$ARM_LIB_STACK$$ZI$$Limit, Reset_Handler };
void Reset_Handler(void) {
  LowLevelInit(); SCB->VTOR = (unsigned)&Image$$Vector_region$$Base; __main();
}""")
        self.assertIn('section(".isr_vector")', result)
        self.assertIn("_estack", result)
        self.assertLess(result.index("LowLevelInit();"), result.index("__libc_init_array();"))
        self.assertNotIn("__main(", result)
