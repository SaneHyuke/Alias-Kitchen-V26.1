import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.apktool import install_apktool, run_apktool
from core.binary_manager import BinaryManager


class ApktoolTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.binaries = BinaryManager(self.root / "binaries", "linux_x64")
        self.jar = self.root / "local.jar"
        self.jar.write_bytes(b"test jar")

    @patch("core.apktool._version", return_value="3.1.2")
    def test_install_and_reject_wrong_version(self, _version):
        installed = install_apktool(self.jar, self.binaries)
        self.assertEqual(installed.read_bytes(), b"test jar")
        self.jar.write_bytes(b"other jar")
        with patch("core.apktool._version", return_value="3.0.3"):
            with self.assertRaises(ValueError):
                install_apktool(self.jar, self.binaries)
        self.assertEqual(installed.read_bytes(), b"test jar")

    @patch("core.apktool._java", return_value="java")
    @patch("core.apktool._version", return_value="3.1.2")
    @patch("core.apktool.subprocess.run")
    def test_decode_and_no_overwrite(self, run, _version, _java):
        install_apktool(self.jar, self.binaries)
        apk = self.root / "input.apk"
        apk.touch()
        dest = self.root / "decoded"
        run.return_value.returncode = 0
        run.return_value.stdout = "decoded"
        self.assertEqual(run_apktool("decode", apk, dest, self.binaries), "decoded")
        self.assertEqual(run.call_args.args[0][-4:], ["d", str(apk), "-o", str(dest)])
        dest.mkdir()
        with self.assertRaises(ValueError):
            run_apktool("decode", apk, dest, self.binaries)

    @patch("core.apktool._java", return_value="java")
    @patch("core.apktool._version", return_value="3.1.2")
    @patch("core.apktool.subprocess.run")
    def test_build_requires_project_metadata(self, run, _version, _java):
        install_apktool(self.jar, self.binaries)
        project = self.root / "project"
        project.mkdir()
        dest = self.root / "out.apk"
        with self.assertRaises(ValueError):
            run_apktool("build", project, dest, self.binaries)
        (project / "apktool.yml").touch()
        run.return_value.returncode = 0
        run.return_value.stdout = "built"
        self.assertEqual(run_apktool("build", project, dest, self.binaries), "built")
        self.assertEqual(run.call_args.args[0][-4:], ["b", str(project), "-o", str(dest)])


if __name__ == "__main__":
    unittest.main()
