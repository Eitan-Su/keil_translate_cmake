import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import freertos_ports as ports
from keil_to_cmake import KeilProjectToCMake
from tools import prepare_freertos


class PortTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.kernel = self.root / "FreeRTOS"
        self.rvds = self.kernel / "RVDS/ARM_CM3"
        self.rvds.mkdir(parents=True)
        (self.kernel / "include").mkdir()
        for relative in ("include/FreeRTOS.h", "include/task.h", "tasks.c",
                         "RVDS/ARM_CM3/port.c", "RVDS/ARM_CM3/portmacro.h"):
            (self.kernel / relative).write_bytes(b"/* kernel */\r\n")
        self.files = {"port.c": "/* official source */\n", "portmacro.h": "/* official header */\n"}
        self.port = ports.Port("1.0.0", "ARM_CM3", "a" * 40, (ports.input_digest(self.kernel, self.rvds),),
                               *(hashlib.sha256(v.encode()).hexdigest() for v in self.files.values()))
        self.bundle = self.root / "bundle.json"
        self.parser = KeilProjectToCMake(str(self.root / "app.uvprojx"))
        self.parser.source_files = [str(self.rvds / "port.c")]
        self.parser.cpu = "Cortex-M3"
        self.parser._add_include_path(str(self.rvds))
        for module in (ports, prepare_freertos):
            self.enterContext(patch.multiple(module, BUNDLE=self.bundle, PORTS=(self.port,)))

    def test_match_accepts_line_endings_only(self):
        self.assertEqual(ports.match(self.rvds, "cortex-m3"), self.port)
        self.assertIsNone(ports.match(self.rvds, "cortex-m4"))
        tasks = self.kernel / "tasks.c"
        tasks.write_bytes(b"/* kernel */\n")
        self.assertEqual(ports.match(self.rvds, "cortex-m3"), self.port)
        tasks.write_bytes(b"/* patched */\n")
        self.assertIsNone(ports.match(self.rvds, "cortex-m3"))
        tasks.unlink()
        self.assertIsNone(ports.match(self.rvds, "cortex-m3"))

    def test_local_port_has_priority_and_incomplete_port_is_preserved(self):
        gcc = self.kernel / "GCC/ARM_CM3"
        gcc.mkdir(parents=True)
        (gcc / "port.c").touch()
        self.parser._prepare_freertos_ports(str(self.root / "out"))
        self.assertEqual(self.parser._gcc_freertos_port(self.rvds), self.rvds)
        (gcc / "portmacro.h").touch()
        self.parser._prepare_freertos_ports(str(self.root / "out"))
        self.assertEqual(self.parser._gcc_freertos_port(self.rvds / "port.c"), gcc / "port.c")
        self.assertEqual(self.parser._gcc_freertos_port(self.rvds), gcc)

    def test_vendor_layouts_and_wch_handler_mapping(self):
        (self.kernel / "source").mkdir()
        (self.kernel / "tasks.c").rename(self.kernel / "source/tasks.c")
        self.assertEqual(ports.match(self.rvds, "cortex-m3"), self.port)
        (self.kernel / "source").rename(self.kernel / "src")
        (self.kernel / "include").rename(self.kernel / "inc")
        with patch.object(ports, "_WCH_CM3", self.port.inputs[0]):
            matched = ports.match(self.rvds, "cortex-m3")
        self.assertTrue(matched.map_handlers)
        self.assertFalse(self.port.map_handlers)
        self.bundle.write_text(json.dumps({self.port.name: self.files}))
        result = ports.stage(matched, self.root / "out")
        code = (result / "port.c").read_text()
        self.assertIn("#define xPortSysTickHandler SysTick_Handler", code)
        self.assertIn("#define vPortSVCHandler SVC_Handler", code)
        self.assertIn("#define xPortPendSVHandler PendSV_Handler", code)
        (self.kernel / "src/tasks.c").write_bytes(b"patched")
        self.assertIsNone(ports.match(self.rvds, "cortex-m3"))

    def test_retries_short_network_outage_before_validation(self):
        with patch("time.sleep"), patch("urllib.request.urlopen", side_effect=[
            OSError("timeout"), *(io.BytesIO(v.encode()) for v in self.files.values())
        ]) as fetch:
            prepare_freertos.prepare()
        self.assertEqual(fetch.call_count, 3)
        self.assertEqual(json.loads(self.bundle.read_bytes()), {self.port.name: self.files})

    def test_checked_bundle_only_and_offline_conversion(self):
        out = self.root / "out"
        with self.assertRaisesRegex(ValueError, "prepare_freertos"):
            self.parser._prepare_freertos_ports(str(out))
        for files in ({}, {**self.files, "port.c": "other"}, {**self.files, "extra": "data"}):
            self.bundle.write_text(json.dumps({self.port.name: files}))
            with self.assertRaisesRegex(ValueError, "FreeRTOS"):
                self.parser._prepare_freertos_ports(str(out))
        self.assertFalse(out.exists())
        self.bundle.write_text(json.dumps({self.port.name: self.files}))
        with patch("urllib.request.urlopen", side_effect=AssertionError("unexpected network")):
            prepare_freertos.prepare()
            self.parser._prepare_freertos_ports(str(out))
        staged = out / "cmake/sources/FreeRTOS" / self.port.name
        self.assertEqual(self.parser._prepared_gcc_include_paths(str(out)), [str(staged)])
        self.assertEqual(self.parser._gcc_freertos_port(self.rvds / "port.c"), staged / "port.c")
        for name, content in self.files.items():
            self.assertEqual((staged / name).read_bytes(), content.encode())
            self.assertEqual((self.rvds / name).read_bytes(), b"/* kernel */\r\n")

    def test_only_replace_cached_data_after_both_files_pass(self):
        self.bundle.write_bytes(b"invalid")
        with patch("urllib.request.urlopen", side_effect=[io.BytesIO(self.files["port.c"].encode()), io.BytesIO(b"invalid")]):
            with self.assertRaisesRegex(ValueError, "portmacro.h"):
                prepare_freertos.prepare()
        self.assertEqual(self.bundle.read_bytes(), b"invalid")
        with patch("urllib.request.urlopen", side_effect=[io.BytesIO(v.encode()) for v in self.files.values()]):
            prepare_freertos.prepare()
        self.assertEqual(json.loads(self.bundle.read_bytes()), {self.port.name: self.files})

    def test_port_keeps_original_link_order_across_output_directories(self):
        self.bundle.write_text(json.dumps({self.port.name: self.files}))
        first, last = self.root / "Board.c", self.root / "Tasks.c"
        first.touch()
        last.touch()
        self.parser.source_files.extend([str(last), str(first)])
        for directory in ("A-export", "Z-export"):
            with self.subTest(directory=directory):
                out = self.root / directory
                self.parser._prepare_freertos_ports(str(out))
                port = out / "cmake/sources/FreeRTOS" / self.port.name / "port.c"
                self.assertEqual(self.parser._gcc_source_files(), [str(first), str(port), str(last)])

    def test_conflicting_cm7_source_requires_matching_cm4_include(self):
        base = self.kernel / "portable"
        rvds = base / "RVDS/ARM_CM7/r0p1"
        cm4 = base / "RVDS/ARM_CM4F"
        gcc = base / "GCC/ARM_CM4F"
        for directory in (rvds, cm4, gcc, base / "GCC/ARM_CM7/r0p1"):
            directory.mkdir(parents=True)
            (directory / "port.c").touch()
            (directory / "portmacro.h").touch()
        self.parser.cpu = "Cortex-M7"
        self.assertEqual(self.parser._gcc_freertos_port(rvds), base / "GCC/ARM_CM7/r0p1")
        self.parser.cpu = "Cortex-M4"
        self.assertEqual(self.parser._gcc_freertos_port(rvds), rvds)
        self.parser._add_include_path(str(cm4))
        self.assertEqual(self.parser._gcc_freertos_port(rvds / "port.c"), gcc / "port.c")
        self.assertTrue(any("冲突" in msg for msg in self.parser.warnings))
        self.parser._add_include_path(str(rvds))
        self.assertEqual(self.parser._gcc_freertos_port(rvds), rvds)
