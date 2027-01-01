import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from astrobotik_doctor import __main__ as doctor

class DoctorTests(unittest.TestCase):
    def test_gib(self):
        self.assertEqual(doctor.gib(16 * doctor.GIB), 16.0)
        self.assertIsNone(doctor.gib(None))
        self.assertIsNone(doctor.gib(-1))

    def test_default_no_network(self):
        with patch.object(doctor.socket, "create_connection") as connect:
            result = doctor.report()
            connect.assert_not_called()
        self.assertTrue(all(v["loopback_reachable"] is None for v in result["local_ai"].values()))

    def test_probe_fixed_loopback(self):
        with patch.object(doctor.socket, "create_connection") as connect:
            result = doctor.report(True)
        self.assertEqual([x.args[0] for x in connect.call_args_list],
                         [("127.0.0.1", 1234), ("127.0.0.1", 11434)])
        self.assertTrue(all(v["loopback_reachable"] for v in result["local_ai"].values()))

    def test_port_error(self):
        with patch.object(doctor.socket, "create_connection", side_effect=OSError):
            self.assertFalse(doctor.check_port(1234))

    def test_no_paths_from_which(self):
        with patch.object(doctor.shutil, "which", return_value="/home/private-user/secret"):
            output = json.dumps(doctor.report())
        self.assertNotIn("private-user", output)
        self.assertNotIn("secret", output)

    def test_disk_unavailable(self):
        with patch.object(doctor.shutil, "disk_usage", side_effect=PermissionError):
            self.assertIsNone(doctor.report()["storage"]["free_gib"])

    def test_mac_memory(self):
        with patch.object(doctor.platform, "system", return_value="Darwin"), \
             patch.object(doctor.subprocess, "check_output", return_value=b"17179869184\n"):
            self.assertEqual(doctor.memory_bytes(), 16 * doctor.GIB)

    def test_mac_missing_sysctl(self):
        with patch.object(doctor.platform, "system", return_value="Darwin"), \
             patch.object(doctor.subprocess, "check_output", side_effect=OSError):
            self.assertIsNone(doctor.memory_bytes())

    def test_windows_memory(self):
        class Kernel:
            @staticmethod
            def GlobalMemoryStatusEx(pointer):
                pointer._obj.total = 32 * doctor.GIB
                return 1
        class Windll:
            kernel32 = Kernel()
        with patch.object(doctor.platform, "system", return_value="Windows"), \
             patch.object(doctor.ctypes, "windll", Windll(), create=True):
            self.assertEqual(doctor.memory_bytes(), 32 * doctor.GIB)

    def test_tips(self):
        data = doctor.report()
        data["system"]["physical_ram_gib"] = 16
        data["storage"]["free_gib"] = 8
        data["tools_on_path"]["git"] = False
        tips = doctor.guidance(data, "ru")
        self.assertTrue(any("4–9B" in t for t in tips))
        self.assertTrue(any("Мало свободного" in t for t in tips))
        self.assertTrue(any("Git" in t for t in tips))

    def test_cli_json(self):
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(doctor.main(["--json", "--lang", "ru"]), 0)
        data = json.loads(output.getvalue())
        self.assertEqual(data["schema_version"], 1)
        self.assertIsInstance(data["guidance"], list)

if __name__ == "__main__":
    unittest.main()
