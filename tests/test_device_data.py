"""Independent device expectations and portable CMSIS-Pack fixtures."""
import csv
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

import devices
from devices.holtek import startup as holtek_startup
from devices.pdsc import profiles
from devices.same70 import flash_layout, startup as same70_startup
from firmware_validation import target_regions
from keil_to_cmake import GenerationOptions, KeilProjectToCMake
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
        self.assertGreaterEqual(len(names), 5800)
        self.assertFalse(set(names).intersection(data["aliases"]))
        self.assertLessEqual({n.upper() for n in data["aliases"].values()}, set(names))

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
        self.assertGreaterEqual(len(rows), 50)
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
        for macro in ("BOOTLOADER", "SOFTDEVICE_PRESENT", "S132", "USE_TRUSTZONE"):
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
