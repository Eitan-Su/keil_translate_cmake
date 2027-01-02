from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import devices
from devices.huada import flash_sections
from devices.stm32 import fixed_pools, pool_sections
from keil_to_cmake import KeilProjectToCMake


class MultivendorTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.parser = KeilProjectToCMake(str(self.root / "board.uvprojx"))

    def test_nordic_startup_checks_vectors_reset_and_common_script(self):
        arm = self.root / "arm_startup_nrf52.s"
        gcc = self.root / "gcc_startup_nrf52.S"
        linker = self.root / "nrf52_xxaa.ld"
        linker.write_text("INCLUDE nrf_common.ld\n")
        (self.root / "nrf_common.ld").touch()
        entries = ["__initial_sp", "Reset_Handler"] + ["0"] * 14 + ["POWER_CLOCK_IRQHandler"]
        text = (" AREA RESET, DATA\n EXPORT __Vectors\n ; DCD Comment\n__Vectors " +
                "\n ; DCD Reserved \n ".join("DCD " + name for name in entries) +
                "\n__Vectors_End\nReset_Handler PROC\n EXPORT Reset_Handler [WEAK]\n IMPORT SystemInit\n"
                " IMPORT __main\n LDR R0, =SystemInit\n BLX R0\n LDR R0, =__main\n BX R0\n ENDP\n")
        arm.write_text(text)
        gcc.write_text("__isr_vector:\n" + "".join(".long " + n + "\n" for n in ["__StackTop", *entries[1:]]))
        self.parser.source_files = [str(arm)]
        self.parser.device_name = "nRF52832_xxAA"
        self.assertEqual(self.parser._parse_armasm_vector_entries(arm), entries)
        replacements = {}
        self.parser._match_nordic_startup(linker, replacements)
        self.assertEqual(replacements, {str(arm): gcc})
        for old, new in (("POWER_CLOCK_IRQHandler", "Other_IRQHandler"), (" BLX R0", " BLX R0\n BL BoardInit")):
            arm.write_text(text.replace(old, new))
            with self.assertRaisesRegex(ValueError, "Nordic"):
                self.parser._match_nordic_startup(linker, {})
        self.parser.device_name = "HC32F460JEUA"
        self.assertFalse(self.parser._matches_linker_device(linker))

    def test_nordic_port_and_rtthread_context_need_matching_sdk(self):
        base = self.root / "FreeRTOS/portable"
        for path in (base / "GCC/nrf52/port.c", base / "GCC/nrf52/portmacro.h",
                     base.parent / "source/include/FreeRTOS.h", base / "CMSIS/nrf52/port_cmsis.c"):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        port = base / "ARM/nrf52/port.c"
        self.parser.device_name = "nRF51822_xxAA"
        self.assertEqual(self.parser._gcc_freertos_port(port), port)
        self.parser.device_name = "nRF52832_xxAA"
        self.assertEqual(self.parser._gcc_freertos_port(port), base / "GCC/nrf52/port.c")
        (base / "CMSIS/nrf52/port_cmsis.c").unlink()
        self.assertEqual(self.parser._gcc_freertos_port(port), port)
        context = self.root / "libcpu/arm/cortex-m3/context_rvds.S"
        context.parent.mkdir(parents=True)
        context.with_name("cpuport.c").touch()
        gcc = context.with_name("context_gcc.S")
        gcc.touch()
        self.parser.cpu = "Cortex-M4"
        self.assertEqual(self.parser._map_source_for_gcc(str(context)), str(context))
        self.parser.cpu = "Cortex-M3"
        self.assertEqual(self.parser._map_source_for_gcc(str(context)), str(gcc))

    def test_rtthread_entry_requires_startup_and_keeps_registration_sections(self):
        source = self.root / "components.c"
        code = "#ifdef RT_USING_USER_MAIN\nvoid $Sub$$main(void);\nint entry(void) { rtthread_startup(); }\n#endif"
        self.parser.source_files = [str(source)]
        source.write_text("/*" + code + "*/\n")
        self.assertFalse(self.parser._rtthread_entry())
        source.write_text(code)
        self.assertTrue(self.parser._rtthread_entry())
        self.parser.flash_origin, self.parser.ram_origin = 0x8000000, 0x20000000
        self.parser.flash_length = self.parser.ram_length = 0x10000
        script = Path(self.parser._generate_fallback_gcc_linker_script(str(self.root))).read_text()
        for item in ("SORT(.rti_fn.*)", "KEEP(*(FSymTab))", "KEEP(*(VSymTab))"):
            self.assertIn(item, script)

    def test_huadas_fixed_icg_precedes_commands_in_any_source_order(self):
        icg = self.root / "hc32f46x_icg.c"
        console = self.root / "console.c"
        icg.write_text('at(0x400)\nsection(".icg_sec")')
        console.write_text("__console_cmd_start __console_cmd_end")
        console.with_suffix(".h").write_text('section("ConsoleCmdTab")')
        script = flash_sections([icg, console], 0)
        self.assertEqual(flash_sections([console, icg], 0), script)
        self.assertLess(script.index(".icg_sec 0x400"), script.index(".console_cmd"))
        with self.assertRaisesRegex(ValueError, "ICG"):
            flash_sections([icg], 0x1000)

    def test_f407_fixed_pools_require_known_placement_and_ne3_initialization(self):
        allocator, sram, main = [self.root / name for name in ("malloc.c", "sram.c", "main.c")]
        preset = devices.lookup("STM32F407ZGTx")
        code, header = "#if !(__ARMCC_VERSION >= 6010050)\n", "#define MT_TYPE uint16_t\n"
        for i, size, address in ((2, 60, "0x10000000"), (3, 500, "0x68000000")):
            code += (f"static __align(64) uint8_t mem{i}base[MEM{i}_MAX_SIZE] __attribute__((at({address})));\n"
                     f"static MT_TYPE mem{i}mapbase[MEM{i}_ALLOC_TABLE_SIZE] "
                     f"__attribute__((at({address}+MEM{i}_MAX_SIZE)));\n")
            header += (f"#define MEM{i}_MAX_SIZE {size} * 1024\n#define MEM{i}_BLOCK_SIZE 32\n"
                       f"#define MEM{i}_ALLOC_TABLE_SIZE MEM{i}_MAX_SIZE/MEM{i}_BLOCK_SIZE\n")
        allocator.write_text(code + "#endif\n")
        allocator.with_suffix(".h").write_text(header)
        sram.write_text("#if SRAM_FSMC_NEX == 3\n#endif\n")
        sram.with_suffix(".h").write_text("#define SRAM_FSMC_NEX 3\n")
        main.write_text("sram_init(); my_mem_init(SRAMEX); my_mem_init(SRAMCCM);")
        sources = [allocator, sram, main]
        pools = fixed_pools(preset, sources, True, generating=True)
        self.assertEqual([p["length"] for p in pools], [65280, 544000])
        _, sections = pool_sections(pools)
        self.assertIn("KEEP(*(.bss.mem3mapbase))", "\n".join(sections))
        self.assertFalse(fixed_pools(preset, sources, False))
        for path, bad in ((main, "sram_init();"), (sram.with_suffix(".h"), "#define SRAM_FSMC_NEX 2\n"),
                          (allocator.with_suffix(".h"), header.replace("60 *", "64 *"))):
            original = path.read_text()
            path.write_text(bad)
            with self.assertRaisesRegex(ValueError, "FSMC"):
                fixed_pools(preset, sources, True, generating=True)
            path.write_text(original)

    def test_legacy_declarations_only_change_exact_signatures(self):
        text = "#define OS_API_H\n#include <time.h>\ntypedef unsigned int time_t;\n"
        self.assertNotIn("typedef", self.parser._newlib_time_header("os_api.h", text))
        self.assertIsNone(self.parser._newlib_time_header("other.h", text))
        self.assertIsNone(self.parser._newlib_time_header("os_api.h", text + "time_t data;\n"))
        proto = "static int read_data(void);\nextern int read_data(void);\n"
        result, count = self.parser._remove_conflicting_static_prototypes(proto, {"read_data"})
        self.assertEqual((result.strip(), count), ("static int read_data(void);", 1))
        asm = ("__asm void HardFault_Handler(void) { IMPORT save_fault TST LR, #4 ITE EQ "
               "MRSEQ R0, MSP MRSNE R0, PSP MOV R1, LR B save_fault }")
        translated, names = self.parser._patch_armcc_embedded_assembly(asm)
        self.assertEqual(names, ["HardFault_Handler"])
        self.assertIn("b save_fault", translated)
        different = asm.replace("B save_fault", "B another")
        self.assertEqual(self.parser._patch_armcc_embedded_assembly(different), (different, []))
