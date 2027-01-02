"""Exercise Keil memory layouts with both generated fixtures and the Arm toolchain."""

import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

import keil_build
from keil_to_cmake import GenerationOptions, KeilProjectToCMake
from firmware_validation import effective_regions, image_suffixes, inspect_elf, target_regions
import memory_layout as memory


def scatter_file(flash=0x08000000, ram=0x60000000, rom=0x90000000):
    return f""" ; the braces in this comment {{}} are not regions
LR_CODE {flash:#x} 0x10000 {{
  ER_CODE +0 0x10000 {{ *.o (RESET, +First) .ANY (+RO) }}
  RW_PRIMARY 0x20000000 (0x4000) {{ .ANY (+RW +ZI) }}
  RW_HOLD {ram:#x} UNINIT 0x100 {{ *(.scratch) }}
  RW_DATA {ram+0x100:#x} 0x100 {{ *(.extdata) }}
  RW_ZERO {ram+0x200:#x} 0x100 {{ *(.bss.more) }}
}}
LR_RES {rom:#x} 0x1000 {{ ASSETS {rom:#x} FIXED 0x1000 {{ *(.assets) }} }}
"""


STARTUP = """AREA RESET, DATA, READONLY
 EXPORT __Vectors
__Vectors DCD __initial_sp
 DCD Reset_Handler
__Vectors_End
 THUMB
Reset_Handler PROC
 EXPORT Reset_Handler [WEAK]
 IMPORT SystemInit
 IMPORT __main
 LDR R0, =SystemInit
 BLX R0
 LDR R0, =__main
 BX R0
 ENDP
 END
"""

SOURCE = r"""
__attribute__((section(".scratch"))) volatile unsigned char hold[3];
__attribute__((section(".extdata"))) volatile unsigned char data[3] = {13, 14, 15};
__attribute__((section(".bss.more"))) volatile unsigned char zero[5];
__attribute__((section(".assets"),used)) const unsigned char asset[] = {1, 3, 5, 7, 9};
volatile unsigned char ready = 21;
volatile unsigned char initialized;

void SystemInit(void) {
    hold[2] = 65;
    zero[0] = zero[4] = 99;
    data[0] = data[2] = 0;
    ready = 0;
}
__attribute__((constructor)) void check_before_main(void) {
    initialized = (data[0] == 13 && data[2] == 15 && !zero[0] && !zero[4] &&
                   hold[2] == 65 && ready == 21);
}
int main(void) {
    /* QEMU semihosting SYS_EXIT_EXTENDED. Only invoked on the simulated board. */
    unsigned block[] = {0x20026, initialized ? 0 : 1};
    register unsigned r0 __asm("r0") = 0x20;
    register void *r1 __asm("r1") = block;
    __asm volatile ("bkpt #0xab" : : "r"(r0), "r"(r1) : "memory");
    for (;;) {}
}
"""


def write_project(folder, flash, ram, rom, *, xml_memory=True):
    folder.mkdir(exist_ok=True)
    (folder / "board.sct").write_text(scatter_file(flash, ram, rom), encoding="utf-8")
    (folder / "startup_device.s").write_text(STARTUP, encoding="utf-8")
    (folder / "main.c").write_text(SOURCE, encoding="utf-8")
    project = folder / "Multi.uvprojx"
    banks = f"IRAM(0x20000000,0x5000) IROM({flash:#x},0x10000)" if xml_memory else ""
    project.write_text(f"""<Project><Targets><Target>
      <TargetName>Multi</TargetName><TargetOption><TargetCommonOption>
        <Device>Demo</Device><Cpu>{banks} CPUTYPE("Cortex-M3") ELITTLE</Cpu>
        <OutputName>Multi</OutputName></TargetCommonOption>
        <TargetArmAds><LDads><umfTarg>0</umfTarg><useFile>1</useFile>
        <ScatterFile>board.sct</ScatterFile></LDads></TargetArmAds>
      </TargetOption>
      <Groups><Group><GroupName>Sources</GroupName><Files>
        <File><FileName>main.c</FileName><FileType>1</FileType><FilePath>main.c</FilePath></File>
        <File><FileName>startup_device.s</FileName><FileType>2</FileType><FilePath>startup_device.s</FilePath></File>
      </Files></Group></Groups>
    </Target></Targets></Project>""", encoding="utf-8")
    return project


@unittest.skipUnless(all(shutil.which(tool) for tool in ("arm-none-eabi-gcc", "cmake", "ninja")),
                     "requires the Arm GNU toolchain, CMake and Ninja")
class FirmwareTests(unittest.TestCase):
    def build(self, flash, ram, rom, *, xml_memory=True):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        project = write_project(root / "project", flash, ram, rom, xml_memory=xml_memory)
        snapshot = {p: p.read_bytes() for p in project.parent.iterdir()}
        output = root / "generated"
        options = GenerationOptions(compiler="gcc", generator="Ninja", build_dir="build-gcc").normalized()
        converter = KeilProjectToCMake(str(project))
        self.assertTrue(converter.parse(), converter.last_error)
        self.assertTrue(converter.generate_cmake(str(output), False, options), converter.last_error)
        result = converter.validate_generated_build(str(output), options)
        self.assertEqual(result.status, "success", str(result.diagnostics) + str(result.build)[-2000:])
        self.assertEqual(snapshot, {p: p.read_bytes() for p in project.parent.iterdir()})
        report = json.loads((output / "conversion-report.json").read_bytes())
        regions = effective_regions(target_regions(ET.parse(project).find(".//Target")), report)
        self.assertEqual(report["binary_images"], [{"file": "Multi.bin", "origin": flash},
                                                  {"file": "Multi.ASSETS.bin", "origin": rom}])
        self.assertEqual(set(image_suffixes(regions)), {".hex", ".bin", ".ASSETS.bin"})
        elf = output / options.build_dir / "Multi.elf"
        stats = inspect_elf(elf, regions, functions={"main", "SystemInit", "check_before_main"})
        self.assertEqual(stats["status"], "verified")
        self.assertEqual(stats["vector_address"], flash)
        self.assertEqual(stats["initial_stack"], 0x20004000)
        self.assertEqual({r["init"]: r["origin"] for r in regions if "init" in r},
                         {"uninit": ram, "copy": ram+0x100, "zero": ram+0x200, "flash": rom})
        self.assertLessEqual(elf.with_suffix(".bin").stat().st_size, 0x10000)
        self.assertEqual(elf.with_suffix(".ASSETS.bin").read_bytes(), bytes([1, 3, 5, 7, 9]))
        # Intel HEX must preserve the full address even if the external image precedes the main one.
        data = {}
        upper = 0
        for line in elf.with_suffix(".hex").read_text().splitlines():
            row = bytes.fromhex(line[1:])
            self.assertEqual(sum(row) % 256, 0)
            if row[3] in (2, 4):
                upper = int.from_bytes(row[4:-1], "big") << (4 if row[3] == 2 else 16)
            elif row[3] == 0:
                start = upper + int.from_bytes(row[1:3], "big")
                data.update(enumerate(row[4:-1], start))
        self.assertEqual(bytes(data[rom+i] for i in range(5)), bytes([1, 3, 5, 7, 9]))
        self.assertEqual(bytes(data[flash+i] for i in range(8)), elf.with_suffix(".bin").read_bytes()[:8])
        return elf, regions

    def test_noncontiguous_images_and_modified_bin(self):
        for ram, rom in ((0x60000000, 0x90000000), (0xC0700000, 0x04000000)):
            with self.subTest(ram=ram, rom=rom):
                elf, regions = self.build(0x08000000, ram, rom)
                elf.with_suffix(".ASSETS.bin").write_bytes(bytes(5))
                with self.assertRaisesRegex(ValueError, "external image"):
                    inspect_elf(elf, regions)

    def test_only_the_scatter_supplies_the_addresses(self):
        self.build(0x08008000, 0x67020000, 0x92000000, xml_memory=False)

    @unittest.skipUnless(shutil.which("go"), "requires the desktop Go toolchain")
    def test_desktop_lists_split_flash_with_its_address(self):
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            project = write_project(root / "project", 0x08000000, 0x63400000, 0x91040000)
            request = {"project": str(project), "output": str(root / "output"), "validate": True, "vscode": True}
            run = subprocess.run(["go", "run", "./cmd/keilforge", "convert"], input=json.dumps(request) + "\n",
                                 cwd=Path(__file__).resolve().parents[1], capture_output=True, timeout=120,
                                 encoding="utf-8", env=dict(os.environ, KEILFORGE_PYTHON=sys.executable))
            self.assertEqual(run.returncode, 0, run.stdout[-1000:] + run.stderr[-500:])
            files = json.loads(run.stdout.splitlines()[-1])["data"]["artifacts"]
            self.assertEqual(len(files), 4)
            self.assertIn({"name": "Multi.ASSETS.bin", "region": "ASSETS",
                           "address": "0x91040000", "bytes": 5}, files)
            self.assertFalse((root / "output/.vscode/jlink_flash_bin.jlink").exists())

    @unittest.skipUnless(shutil.which("qemu-system-arm"), "QEMU is optional")
    def test_reset_initializes_memory_before_constructors(self):
        # Split the LM3S's own memory to exercise the reset routine without assuming an external bus.
        elf, _ = self.build(0, 0x20008000, 0x30000)
        run = subprocess.run(["qemu-system-arm", "-M", "lm3s6965evb", "-nographic", "-no-reboot",
                              "-semihosting-config", "enable=on,target=native", "-kernel", str(elf)],
                             capture_output=True, timeout=10)
        self.assertEqual(run.returncode, 0, run.stderr[-500:])


class LayoutTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.flash = 0x08000000, 0x10000
        self.ram = 0x20000000, 0x5000

    def test_scatter_changes_only_selected_sections(self):
        layout = memory.Layout(self.flash, self.ram)
        memory.scatter(scatter_file(), layout)
        self.assertEqual(layout.ram, (0x20000000, 0x4000))
        self.assertEqual([r.init for r in layout.extra], ["uninit", "copy", "zero", "flash"])
        _, sections = layout.linker_blocks()
        text = "\n".join(sections)
        self.assertIn("KEEP(*(.scratch))", text)
        self.assertIn("} > RW_DATA AT > FLASH", text)
        self.assertIn("SIZEOF(.kf_ASSETS) > 0", text)
        calls = "\n".join(layout.startup())
        self.assertNotIn("RW_HOLD", calls)
        self.assertNotIn("ASSETS", calls)
        self.assertIn("RW_DATA_load", calls)
        self.assertIn("RW_ZERO_start", calls)
        self.assertNotIn("RW_ZERO_load", calls)

    def test_primary_offsets_and_comments(self):
        path = self.root / "layout.sct"
        text = """; ignored { { {
            CODE 0x8000000 0x10000 {
             RO +0 0x10000 { .ANY(+RO) } /* { } */
             RW 0x20000000 0x5000 { .ANY(+RW +ZI) }
            }"""
        path.write_text(text)
        self.assertFalse(memory.needs_layout(path, self.flash, self.ram))
        offset = text.replace("0x8000000", "0x8001000").replace("0x10000", "0xf000")
        offset = offset.replace("0x20000000 0x5000", "0x20001000 0x3000")
        path.write_text(offset)
        self.assertTrue(memory.needs_layout(path, self.flash, self.ram))
        layout = memory.Layout(self.flash, self.ram)
        memory.scatter(offset, layout)
        self.assertEqual(layout.flash, (0x08001000, 0xf000))
        self.assertEqual(layout.ram, (0x20001000, 0x3000))
        converter = KeilProjectToCMake(str(self.root / "app.uvprojx"))
        converter.flash_origin = self.flash[0]
        converter._layout = layout
        self.assertEqual(converter._flash_load_address(), 0x08001000)

    def test_old_generated_scatter_must_match_every_execution_region(self):
        path = self.root / "board.sct"
        text = scatter_file()
        path.write_text(text)
        layout = memory.Layout(self.flash, self.ram)
        memory.scatter(text, layout)
        regions = [keil_build.Execution(r.get("section", "").removeprefix(".kf_") or name,
                                       r["origin"], 8, r["length"], None, r.get("init") == "uninit", False)
                   for r, name in zip(layout.records(), ("ER_CODE", "RW_PRIMARY", "", "", "", ""))]
        self.assertTrue(memory.matches_map(path, regions))
        path.write_text(text.replace("0x60000100", "0x61000000"))
        self.assertFalse(memory.matches_map(path, regions))
        converter = KeilProjectToCMake(str(self.root / "app.uvprojx"))
        converter._layout = layout
        tasks = converter._build_vscode_tasks(self.root, GenerationOptions(compiler="gcc").normalized())
        self.assertFalse(any(t["label"].startswith("Flash ") and " BIN" in t["label"] for t in tasks["tasks"]))

    def test_reject_overflow_conflicts_unknown_selectors_and_attributes(self):
        for original, changed in (
            ("0x60000000", "0xFFFFFFF0"), ("0x60000000", "0x20000010"),
            ("0x60000100", "0x600000fe"), ("0x60000000", "BASE+OFFSET"),
            ("RW_DATA", "rw_hold"), ("RW_DATA", "data;end"), ("RW_ZERO", "NOT/SAFE"),
            ("*(.extdata)", "a.o(.extdata)"), ("*(.extdata)", "*(.scratch)"),
            ("*(.extdata)", ".ANY(+RW +ZI)"), ("*(.extdata)", "*(.text)"),
            ("*(.scratch)", "*(.data.initialized)"), ("*(.extdata)", "*(.extdata) *(.bss.a)"),
            ("UNINIT", "OVERLAY"), ("UNINIT 0x100", "UNINIT 0"), ("0x4000", "0x6000"),
            ("ASSETS 0x90000000", "ASSETS 0x90000010"), ("0x90000000", "0xFFFFFFF0"),
            ("LR_RES", "} LR_RES"), ("0x8000000", "0x8000200"),
            ("RW_HOLD", "ER_CODE"), (".ANY (+RW +ZI)", "network.o(+RW +ZI)"),
            (".ANY (+RO)", "app.o(.text, +LAST) .ANY (+RO)"),
            ("*.o (RESET, +First)", "secure.o (RESET, +First)"),
        ):
            with self.subTest(original=original, changed=changed):
                with self.assertRaises(ValueError):
                    memory.scatter(scatter_file().replace(original, changed), memory.Layout(self.flash, self.ram))

    def test_special_primary_input_must_not_be_replaced_by_a_neighboring_script(self):
        path = self.root / "layout.sct"
        text = """LR 0x8000000 0x10000 {
            ER 0x8000000 0x10000 { *.o(RESET,+First) *(InRoot$$Sections) .ANY(+RO) .ANY(+XO) }
            RW 0x20000000 0x5000 { .ANY(+RW,+ZI) }
        }"""
        path.write_text(text)
        self.assertFalse(memory.needs_layout(path, self.flash, self.ram))
        path.write_text(text.replace(".ANY(+RO)", "app.o(.text, +LAST) .ANY(+RO)"))
        self.assertTrue(memory.needs_layout(path, self.flash, self.ram))
        with self.assertRaisesRegex(ValueError, "专用输入段或排序"):
            memory.scatter(path.read_text(), memory.Layout(self.flash, self.ram))

    def test_reset_order_cannot_drop_unknown_instructions_or_arguments(self):
        self.assertEqual(memory.reset_sequence(STARTUP), ["    bl SystemInit"])
        more = STARTUP.replace("LDR R0, =SystemInit", "BL SetupBus\n LDR R0, =SystemInit")
        self.assertEqual(memory.reset_sequence(more), ["    bl SetupBus", "    bl SystemInit"])
        for bad in ("MOV R1, #4", "LDR R2, =argument", "B early", "BLX R3", "BL Reset_Handler"):
            with self.assertRaisesRegex(ValueError, "复位"):
                memory.reset_sequence(STARTUP.replace("IMPORT __main", bad))

    def test_use_explicit_linker_base_or_enabled_target_bank(self):
        target = ET.fromstring("""<Target><LDads><umfTarg>0</umfTarg><useFile>0</useFile>
          <TextAddressRange>0x00000000</TextAddressRange></LDads>
          <ArmAdsMisc><Im2Chk>1</Im2Chk><OnChipMemories>
            <IROM><StartAddress>0x0</StartAddress><Size>0x80000</Size></IROM>
            <OCR_RVCT4><StartAddress>0x2000</StartAddress><Size>0x4000</Size></OCR_RVCT4>
            <IRAM><StartAddress>0x10000000</StartAddress><Size>0x8000</Size></IRAM>
            <IRAM2><StartAddress>0x2007c000</StartAddress><Size>0x8000</Size></IRAM2>
            <OCR_RVCT10><StartAddress>0x2007c000</StartAddress><Size>0x8000</Size></OCR_RVCT10>
          </OnChipMemories></ArmAdsMisc></Target>""")
        self.assertEqual(memory.primary_address(target, "flash"), 0)
        self.assertEqual(target_regions(target)[0]["length"], 0x80000)
        self.assertEqual(len(target_regions(target)), 3)
        target.find(".//Im2Chk").text = "0"
        target.find(".//umfTarg").text = "1"
        self.assertEqual(len(target_regions(target)), 2)
        self.assertEqual(target_regions(target)[0]["origin"], 0x2000)
        with self.assertRaises(ValueError):
            effective_regions(target_regions(target), {"memory_regions": [
                {"kind": "ram", "origin": 0x2007C000, "length": 0x8000}]})

    def test_switch_data_bank_only_with_matching_stack_and_map(self):
        path = self.root / "areas.sct"
        path.write_text("""LR 0x8000000 0x10000 { ER 0x8000000 0x10000 { .ANY(+RO) }
            RW1 0x20000000 0x5000 { .ANY(+RW +ZI) }
            RW2 0x50000 0x40000 { .ANY(+RW +ZI) } }""")
        second = (0x50000, 0x40000)

        def regions(used):
            return [keil_build.Execution(name, start, count, size, self.flash[0], False, False)
                    for (name, count), (start, size) in zip(
                        (("ER", 0x1000), ("RW1", used), ("RW2", 0x3000)), (self.flash, self.ram, second))]

        build = keil_build.Build(scatter=path, regions=regions(0), stack=0x53000)
        self.assertEqual(memory.alternate_ram(build, self.flash, self.ram, second), second)
        for wrong_stack, used in ((0, 0), (0x20000100, 0), (0x52001, 0), (0x52000, 64), (0x53008, 0)):
            build.stack, build.regions = wrong_stack, regions(used)
            with self.assertRaises(ValueError):
                memory.alternate_ram(build, self.flash, self.ram, second)
        build.stack = 0x52000
        with self.assertRaises(ValueError):
            memory.alternate_ram(build, self.flash, self.ram, (0x40000, 0x40000))



class KeilRecordTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.project = self.root / "old.uvproj"
        self.obj = self.root / "Objects"
        self.obj.mkdir()
        self.log = self.obj / "app.build_log.htm"
        self.log.write_text("Rebuild target 'Board'\n\"Objects\\app.axf\" - 0 Error(s)\n")
        self.target = ET.fromstring(r"""<Target><TargetName>Board</TargetName>
          <TargetOption><TargetCommonOption><OutputDirectory>.\Objects\</OutputDirectory>
            <OutputName>app</OutputName></TargetCommonOption></TargetOption>
          <Groups><Group><Files><File><FilePath>main.c</FilePath></File></Files></Group></Groups>
        </Target>""")
        self.lnp = self.obj / "app.lnp"
        self.lnp.write_text(r'''"Objects\main.o"
"Objects\extra.o"
--list="Objects\app.map" --scatter ".\board.sct" -o Objects\app.axf''')
        (self.root / "board.sct").write_text(scatter_file())
        self.source = self.root / "main.c"
        self.source.write_text('#include "memory.h"\nunsigned char pool[64] __attribute__((at(0x67003000)));\n')
        self.extra = self.root / "middleware/extra.c"
        self.extra.parent.mkdir()
        self.extra.write_text("int service(void) { return 1; }")
        self.header = self.extra.with_name("memory.h")
        self.header.touch()
        (self.obj / "main.d").write_text("Objects\\main.o: main.c\nObjects\\main.o: middleware\\memory.h\n")
        (self.obj / "extra.d").write_text("Objects\\extra.o: middleware\\extra.c\n")
        self.mapfile = self.obj / "app.map"
        self.mapfile.write_text(r"""Image Entry point : 0x08000009
    Execution Region ER_CODE (Base: 0x08000000, Size: 0x00000010, Max: 0x00010000, ABSOLUTE)
    Execution Region POOL (Exec base: 0x67003000, Load base: 0x67003000, Size: 0x40, Max: 0x40, UNINIT)
    main.c                 0x00000000   Number 0 main.o ABSOLUTE
    middleware\extra.c     0x00000000   Number 0 extra.o ABSOLUTE
    pool                   0x67003000   Data 64 main.o(.ARM.__AT_0x67003000)
""")
        # Minimal ARM executable with a vector and a separate empty-on-disk PT_LOAD.
        self.axf = self.obj / "app.axf"
        self.axf.write_bytes(struct.pack("<16sHHIIIIIHHHHHH", b"\x7fELF\x01\x01\x01",
                                         2, 40, 1, 0x08000009, 52, 0, 0, 52, 32, 2, 0, 0, 0)
                             + struct.pack("<8I", 1, 116, 0x08000000, 0x08000000, 16, 16, 5, 4)
                             + struct.pack("<8I", 1, 132, 0x67003000, 0x67003000, 0, 64, 6, 4)
                             + struct.pack("<4I", 0x20005000, 0x08000009, 0, 0))

    def records(self, shared=True):
        return keil_build.read_build(self.project, self.target, shared, self.root, [self.source], 0x08000000)

    def layout(self):
        layout = memory.Layout((0x08000000, 0x10000), (0x20000000, 0x5000))
        memory.add_fixed(layout, self.records(), [self.source])
        return layout

    def test_cross_check_lnp_sources_and_absolute_object(self):
        records = self.records()
        self.assertEqual(records.scatter, self.root / "board.sct")
        self.assertEqual(records.stack, 0x20005000)
        self.assertEqual(records.fixed, {"pool": (0x67003000, 64, "main")})
        self.assertEqual(records.includes, [self.header.parent])
        self.assertEqual(records.sources, [self.extra])
        original = self.source.read_text()
        changed = memory.place_fixed(self.source, original, self.layout())
        self.assertIn('section(".bss.kf_pool")', changed)
        self.assertIn("sizeof(pool) == 64u", changed)
        self.assertEqual(original, self.source.read_text())
        self.assertEqual(records.report(self.root)["extra_sources"], ["middleware/extra.c"])

    def test_no_guess_when_target_or_linker_command_disagrees(self):
        others = [self.target, ET.fromstring(ET.tostring(self.target))]
        self.assertTrue(keil_build.shared_output(self.project, self.target, others))
        others[1].find(".//OutputDirectory").text = "Release"
        self.assertFalse(keil_build.shared_output(self.project, self.target, others))
        original = self.log.read_text()
        for changed in (original.replace("Board", "Other"), original.replace("0 Error", "1 Error"), ""):
            self.log.write_text(changed)
            self.assertFalse(self.records().files)
        self.log.unlink()
        self.assertFalse(self.records().files)
        # A unique target can use cross-checked addresses but cannot add any source without the log.
        self.assertTrue(self.records(False).fixed)
        self.assertFalse(self.records(False).sources)
        self.log.write_text(original)
        self.lnp.write_text(self.lnp.read_text().replace("app.axf", "other.axf"))
        self.assertFalse(self.records().files)

    def test_modified_map_or_axf_does_not_supply_a_fixed_address(self):
        for file, before, after in ((self.mapfile, b"0x08000009", b"0x0800000b"),
                                    (self.mapfile, b"Data 64", b"Data 65"),
                                    (self.mapfile, b"UNINIT", b"ABSOLUTE"),
                                    (self.mapfile, b"_0x67003000", b"_0x67003004"),
                                    (self.axf, b"\x7fELF", b"data"),
                                    (self.axf, struct.pack("<I", 0x67003000), struct.pack("<I", 0x67003008))):
            with self.subTest(before=before):
                original = file.read_bytes()
                file.write_bytes(original.replace(before, after))
                build = self.records()
                self.assertFalse(build.fixed)
                self.assertFalse(build.sources)
                file.write_bytes(original)
        self.axf.write_bytes(self.axf.read_bytes()[:90])
        self.assertFalse(self.records().regions)

    def test_no_recovery_of_excluded_or_mismatched_files(self):
        self.assertTrue(self.records().sources)
        node = ET.SubElement(self.target.find("Groups/Group/Files"), "File")
        ET.SubElement(node, "FilePath").text = "middleware/extra.c"
        ET.SubElement(ET.SubElement(ET.SubElement(node, "FileOption"), "CommonProperty"),
                      "IncludeInBuild").text = "0"
        self.assertFalse(self.records().sources)
        self.target.find("Groups/Group/Files").remove(node)
        # A complete current source tree takes precedence over historical inputs.
        (self.root / "memory.h").touch()
        self.assertFalse(self.records().sources)
        (self.root / "memory.h").unlink()
        (self.root / "extra.c").touch()
        (self.obj / "extra.d").write_text("Objects\\extra.o: extra.c\n")
        self.assertFalse(self.records().sources)

    def test_declaration_must_match_actual_object_and_current_address(self):
        self.source.write_text('unsigned char pool[64] __attribute__((section(".ARM.__at_0x67003000")));')
        layout = self.layout()
        self.assertEqual(layout.extra[0].origin, 0x67003000)
        with self.assertRaisesRegex(ValueError, "声明"):
            memory.place_fixed(self.source, "/* " + self.source.read_text() + " */", layout)
        self.source.write_text(self.source.read_text().replace("0x67003000", "0x66003000"))
        with self.assertRaisesRegex(ValueError, "源码地址"):
            self.layout()

    @unittest.skipUnless(shutil.which("arm-none-eabi-gcc"), "requires the Arm GNU compiler")
    def test_macro_change_is_checked_by_the_compiler(self):
        self.source.write_text("unsigned char pool[COUNT] __attribute__((at(BASE + 0x3000)));")
        changed = memory.place_fixed(self.source, self.source.read_text(), self.layout())
        for base, count, should_pass in (("0x67000000", 64, True), ("0x66000000", 64, False),
                                          ("0x67000000", 32, False)):
            result = subprocess.run(["arm-none-eabi-gcc", "-x", "c", "-fsyntax-only", "-",
                                     "-DBASE=" + base, f"-DCOUNT={count}"], input=changed,
                                    text=True, capture_output=True, timeout=15)
            self.assertEqual(result.returncode == 0, should_pass, result.stderr)
