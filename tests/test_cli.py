import os
import subprocess
import sys
import tempfile
import unittest

MAIN_PATH = os.path.join(os.path.dirname(__file__), "..", "src", "main.py")
BOM = b"\xef\xbb\xbf"


def run_main(arguments):
    result = subprocess.run(
        [sys.executable, MAIN_PATH] + arguments,
        capture_output=True,
        check=False,
    )
    return (
        result.returncode,
        result.stdout.decode("utf-8"),
        result.stderr.decode("utf-8"),
    )


class CliTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def write_file(self, content, name="test.conf"):
        path = os.path.join(self.folder.name, name)
        with open(path, "wb") as file:
            file.write(content)
        return path

    def test_translate_file(self):
        path = self.write_file("def a = 1.5".encode("utf-8"))
        code, out, err = run_main(["--input", path])
        self.assertEqual((code, out, err), (0, "a = 1.5\n", ""))

    def test_short_option(self):
        path = self.write_file("def a = 1.5".encode("utf-8"))
        code, out, _ = run_main(["-i", path])
        self.assertEqual((code, out), (0, "a = 1.5\n"))

    def test_cyrillic_output_is_utf8(self):
        path = self.write_file('def a = "Привет"'.encode("utf-8"))
        code, out, _ = run_main(["--input", path])
        self.assertEqual((code, out), (0, 'a = "Привет"\n'))

    def test_file_with_bom(self):
        path = self.write_file(BOM + b"def a = 1.5")
        code, out, _ = run_main(["--input", path])
        self.assertEqual((code, out), (0, "a = 1.5\n"))

    def test_empty_file(self):
        path = self.write_file(b"")
        code, out, _ = run_main(["--input", path])
        self.assertEqual((code, out), (0, ""))

    def test_missing_file(self):
        path = os.path.join(self.folder.name, "missing.conf")
        code, out, err = run_main(["--input", path])
        self.assertEqual((code, out), (1, ""))
        self.assertIn("не удалось прочитать файл", err)

    def test_folder_instead_of_file(self):
        code, out, err = run_main(["--input", self.folder.name])
        self.assertEqual((code, out), (1, ""))
        self.assertIn("Ошибка:", err)

    def test_wrong_encoding(self):
        path = self.write_file("def a = \"Привет\"".encode("cp1251"))
        code, out, err = run_main(["--input", path])
        self.assertEqual((code, out), (1, ""))
        self.assertIn("UTF-8", err)

    def test_syntax_error(self):
        path = self.write_file(b"def a = 1.0\ndef b = [ 1.0; ]")
        code, out, err = run_main(["--input", path])
        self.assertEqual((code, out), (1, ""))
        self.assertIn("Ошибка: строка 2:", err)

    def test_no_output_on_error(self):
        path = self.write_file(b"def a = 1.0\ndef a = 2.0")
        _, out, _ = run_main(["--input", path])
        self.assertEqual(out, "")

    def test_no_arguments(self):
        code, out, err = run_main([])
        self.assertEqual((code, out), (2, ""))
        self.assertIn("--input", err)


if __name__ == "__main__":
    unittest.main()
