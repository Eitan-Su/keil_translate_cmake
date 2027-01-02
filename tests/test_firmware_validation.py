from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

from firmware_validation import inspect_elf, target_regions
from sdk_sources import BatchError


class FirmwareValidationTests(unittest.TestCase):
    regions = [{"kind": "flash", "origin": 0x08000000, "length": 0x1000},
               {"kind": "ram", "origin": 0x20000000, "length": 0x1000}]

    def fixture(self, path, stack=0x20001000, reset=0x08000009, entry=0x08000009):
        names = b"\0.shstrtab\0.isr_vector\0"
        data = bytearray(512)
        struct.pack_into("<16sHHIIIIIHHHHHH", data, 0, b"\x7fELF\x01\x01\x01" + bytes(9),
                         2, 40, 1, entry, 52, 256, 0x5000000, 52, 32, 1, 40, 3, 1)
        struct.pack_into("<IIIIIIII", data, 52, 1, 128, 0x08000000, 0x08000000, 16, 16, 5, 4)
        struct.pack_into("<II", data, 128, stack, reset)
        struct.pack_into("<IIIIIIIIII", data, 296, 1, 3, 0, 0, 200, len(names), 0, 0, 1, 0)
        struct.pack_into("<IIIIIIIIII", data, 336, 11, 1, 2, 0x08000000, 128, 8, 0, 0, 4, 0)
        data[200:200 + len(names)] = names
        path.write_bytes(data)
        return data

    def test_valid_vector_and_memory_and_missing_metadata(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "firmware.elf"
            self.fixture(path)
            report = inspect_elf(path, self.regions)
            self.assertEqual(report["status"], "verified")
            self.assertFalse(report["hardware_tested"])
            self.assertEqual(inspect_elf(path, [])["status"], "review_required")

    def application_fixture(self, path, *, info=0x12, size=4, handler=0x08000045, dma=0x30040000,
                            dma_size=96, dma_type=0x11, file_size=0):
        # 独立的 ELF32 输入包含两个 Thumb 函数、一条调度异常向量和一块无初值 DMA 内存。
        data = bytearray(1024)
        flash, ram = 0x08000000, 0x30040000
        names = b"\0.shstrtab\0.isr_vector\0.text\0.ethernet_dma\0.symtab\0.strtab\0"
        strings = b"\0main\0PendSV_Handler\0DMARxDscrTab\0"
        struct.pack_into("<16sHHIIIIIHHHHHH", data, 0, b"\x7fELF\x01\x01\x01" + bytes(9),
                         2, 40, 1, flash + 65, 52, 512, 0x5000000, 52, 32, 2, 40, 7, 1)
        struct.pack_into("<IIIIIIII", data, 52, 1, 128, flash, flash, 72, 72, 5, 4)
        struct.pack_into("<IIIIIIII", data, 84, 1, 0, ram, ram, file_size, 96, 6, 4)
        struct.pack_into("<II", data, 128, 0x20001000, flash + 65)
        struct.pack_into("<I", data, 128 + 14 * 4, handler)
        data[200:200 + len(names)] = names
        data[300:300 + len(strings)] = strings
        for index, (name, kind, flags, start, offset, length) in enumerate([
                (b".shstrtab", 3, 0, 0, 200, len(names)), (b".isr_vector", 1, 2, flash, 128, 64),
                (b".text", 1, 6, flash + 64, 192, 8), (b".ethernet_dma", 8, 3, ram, 0, 96),
                (b".symtab", 2, 0, 0, 400, 64), (b".strtab", 3, 0, 0, 300, len(strings))], start=1):
            struct.pack_into("<IIIIIIIIII", data, 512 + 40 * index, names.index(name), kind, flags,
                             start, offset, length, 6 if kind == 2 else 0, 0, 4, 16 if kind == 2 else 0)
        struct.pack_into("<IIIBBH", data, 416, 1, flash + 65, 4, 0x12, 0, 3)
        struct.pack_into("<IIIBBH", data, 432, strings.index(b"PendSV_Handler"), flash + 69, size, info, 0, 3)
        struct.pack_into("<IIIBBH", data, 448, strings.index(b"DMARxDscrTab"), dma, dma_size, dma_type, 0, 4)
        path.write_bytes(data)
        return [*self.regions, {"kind": "reserved", "section": ".ethernet_dma", "origin": ram,
                                "length": 0x8000, "symbols": {"DMARxDscrTab": ram}}]

    def test_application_checks_strong_thumb_functions_and_vectors(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "app.elf"
            regions = self.application_fixture(path)
            handlers = {14: "PendSV_Handler"}
            report = inspect_elf(path, regions, functions=["main"], handlers=handlers)
            self.assertEqual(report["status"], "verified")
            self.assertEqual(report["functions"]["PendSV_Handler"], 0x08000045)
            with self.assertRaisesRegex(BatchError, "missing linked functions"):
                inspect_elf(path, regions, functions=["f_open"])
            for bad in ({"info": 0x22}, {"info": 0x11}, {"size": 0}, {"size": 8}, {"handler": 0x08000041}):
                self.application_fixture(path, **bad)
                with self.subTest(bad=bad), self.assertRaisesRegex(BatchError, "PendSV_Handler"):
                    inspect_elf(path, regions, handlers=handlers)

    def test_dma_needs_bounded_objects_in_an_empty_load_segment(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "app.elf"
            for bad in ({"dma": 0x20000000}, {"dma_size": 97}, {"dma_size": 0}, {"dma_type": 0x12}, {"file_size": 1}):
                regions = self.application_fixture(path, **bad)
                with self.subTest(bad=bad), self.assertRaisesRegex(BatchError, "Ethernet DMA"):
                    inspect_elf(path, regions)

    def test_unsized_assembly_requires_next_strong_thumb_entry(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "app.elf"
            regions = self.application_fixture(path)
            data = bytearray(path.read_bytes())
            struct.pack_into("<I", data, 416 + 8, 0)
            path.write_bytes(data)
            with self.assertRaisesRegex(BatchError, "missing linked"):
                inspect_elf(path, regions, functions=["main"])
            bounds = {"main": "PendSV_Handler"}
            result = inspect_elf(path, regions, functions=["main"], assembly_ends=bounds)
            self.assertEqual(result["functions"]["main"], 0x08000041)
            for field, value in ((4, 0x08000041), (4, 0x0800004D), (12, 0x22), (14, 2)):
                invalid = data.copy()
                struct.pack_into({4: "<I", 12: "<B", 14: "<H"}[field], invalid, 432 + field, value)
                path.write_bytes(invalid)
                with self.assertRaisesRegex(BatchError, "assembly bounds"):
                    inspect_elf(path, regions, functions=["main"], assembly_ends=bounds)

    def test_runtime_vectors_must_be_linked_and_copied_from_flash(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "app.elf"
            self.application_fixture(path, handler=0)
            data = bytearray(path.read_bytes())
            flash, ram = 0x08000000, 0x20000000
            # Flash vectors use a placeholder for PendSV. The runtime table has a strong handler.
            names = b"\0.shstrtab\0.isr_vector\0.text\0.data\0.symtab\0.strtab\0.copy.table\0"
            data[920:920 + len(names)] = names
            struct.pack_into("<H", data, 48, 8)
            for index, name in enumerate((b".shstrtab", b".isr_vector", b".text", b".data", b".symtab", b".strtab"), 1):
                struct.pack_into("<I", data, 512 + 40 * index, names.index(name))
            struct.pack_into("<II", data, 552 + 16, 920, len(names))
            struct.pack_into("<IIIIIIII", data, 52, 1, 128, flash, flash, 84, 84, 5, 4)
            struct.pack_into("<IIIIIIII", data, 84, 1, 832, ram, flash + 84, 64, 64, 6, 4)
            struct.pack_into("<IIIII", data, 512 + 40 * 4 + 4, 1, 3, ram, 832, 64)
            struct.pack_into("<IIIIIIIIII", data, 512 + 40 * 7, names.index(b".copy.table"), 1, 2,
                             flash + 72, 200, 12, 0, 0, 4, 0)
            struct.pack_into("<III", data, 200, flash + 84, ram, 16)
            struct.pack_into("<II", data, 448 + 4, ram, 64)
            data[832:896] = data[128:192]
            struct.pack_into("<I", data, 832 + 14 * 4, flash + 69)
            path.write_bytes(data)
            kwargs = dict(handlers={14: "PendSV_Handler"}, runtime_vectors="DMARxDscrTab")
            self.assertEqual(inspect_elf(path, self.regions, **kwargs)["runtime_vector_address"], ram)
            for offset, value in ((832, 0), (888, 0), (200, 0), (208, 15), (84 + 12, ram)):
                invalid = data.copy()
                struct.pack_into("<I", invalid, offset, value)
                path.write_bytes(invalid)
                with self.subTest(offset=offset), self.assertRaises(BatchError):
                    inspect_elf(path, self.regions, **kwargs)

    def test_rejects_bad_stack_reset_memory_and_truncated_elf(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "firmware.elf"
            for values, message in (({"stack": 0x20001004}, "aligned"), ({"stack": 0x30000000}, "RAM"),
                                    ({"reset": 0x0800000B}, "differs"), ({"entry": 0x08000008}, "Thumb")):
                self.fixture(path, **values)
                with self.subTest(values=values), self.assertRaisesRegex(BatchError, message):
                    inspect_elf(path, self.regions)
            data = self.fixture(path)
            struct.pack_into("<I", data, 52 + 20, 0x2000)
            path.write_bytes(data)
            with self.assertRaisesRegex(BatchError, "exceeds target memory"):
                inspect_elf(path, self.regions)
            path.write_bytes(data[:10])
            with self.assertRaisesRegex(BatchError, "truncated"):
                inspect_elf(path, self.regions)

    def test_vector_must_be_in_the_loaded_image(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "firmware.elf"
            data = self.fixture(path)
            struct.pack_into("<I", data, 336 + 16, 136)
            path.write_bytes(data)
            with self.assertRaisesRegex(BatchError, "load image"):
                inspect_elf(path, self.regions)

    def test_target_memory_override_and_cpu_range_forms(self):
        target = ET.fromstring('''<Target><TargetOption><TargetCommonOption>
            <Cpu>IROM(0x08000000,0x10000) IRAM(0x20000000-0x20001fff)</Cpu>
            </TargetCommonOption></TargetOption><OnChipMemories><OCR_RVCT4>
            <StartAddress>0x08004000</StartAddress><Size>0x8000</Size>
            </OCR_RVCT4></OnChipMemories></Target>''')
        regions = target_regions(target)
        self.assertEqual(regions[0], {"kind": "flash", "origin": 0x08004000, "length": 0x8000})
        self.assertEqual(regions[1]["length"], 0x2000)


if __name__ == "__main__":
    unittest.main()
