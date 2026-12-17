"""Тесты командной строки: запуск src/main.py как отдельной программы."""

import os
import subprocess
import sys
import tempfile
import unittest

MAIN_PATH = os.path.join(os.path.dirname(__file__), "..", "src", "main.py")
BOM = b"\xef\xbb\xbf"


def run_main(arguments):
    """Запускает main.py. Возвращает (код, stdout, stderr) в виде текста."""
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
    """Запуск транслятора с ключом --input."""

    def setUp(self):
        """Создаёт временную папку для файлов конфигурации."""
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def write_file(self, content, name="test.conf"):
        """Записывает байты content во временный файл и возвращает путь."""
        path = os.path.join(self.folder.name, name)
        with open(path, "wb") as file:
            file.write(content)
        return path

    def test_translate_file(self):
        """Результат печатается в стандартный вывод."""
        path = self.write_file("def a = 1.5".encode("utf-8"))
        code, out, err = run_main(["--input", path])
        self.assertEqual((code, out, err), (0, "a = 1.5\n", ""))

    def test_short_option(self):
        """Работает короткий ключ -i."""
        path = self.write_file("def a = 1.5".encode("utf-8"))
        code, out, _ = run_main(["-i", path])
        self.assertEqual((code, out), (0, "a = 1.5\n"))

    def test_cyrillic_output_is_utf8(self):
        """Русский текст выводится в UTF-8."""
        path = self.write_file('def a = "Привет"'.encode("utf-8"))
        code, out, _ = run_main(["--input", path])
        self.assertEqual((code, out), (0, 'a = "Привет"\n'))

    def test_file_with_bom(self):
        """Файл с меткой BOM читается нормально."""
        path = self.write_file(BOM + b"def a = 1.5")
        code, out, _ = run_main(["--input", path])
        self.assertEqual((code, out), (0, "a = 1.5\n"))

    def test_empty_file(self):
        """Пустой файл даёт пустой вывод."""
        path = self.write_file(b"")
        code, out, _ = run_main(["--input", path])
        self.assertEqual((code, out), (0, ""))

    def test_missing_file(self):
        """Несуществующий файл: сообщение и код 1."""
        path = os.path.join(self.folder.name, "missing.conf")
        code, out, err = run_main(["--input", path])
        self.assertEqual((code, out), (1, ""))
        self.assertIn("не удалось прочитать файл", err)

    def test_folder_instead_of_file(self):
        """Папка вместо файла: сообщение и код 1."""
        code, out, err = run_main(["--input", self.folder.name])
        self.assertEqual((code, out), (1, ""))
        self.assertIn("Ошибка:", err)

    def test_wrong_encoding(self):
        """Файл не в UTF-8: сообщение и код 1."""
        path = self.write_file("def a = \"Привет\"".encode("cp1251"))
        code, out, err = run_main(["--input", path])
        self.assertEqual((code, out), (1, ""))
        self.assertIn("UTF-8", err)

    def test_syntax_error(self):
        """Синтаксическая ошибка: сообщение с номером строки и код 1."""
        path = self.write_file(b"def a = 1.0\ndef b = [ 1.0; ]")
        code, out, err = run_main(["--input", path])
        self.assertEqual((code, out), (1, ""))
        self.assertIn("Ошибка: строка 2:", err)

    def test_no_output_on_error(self):
        """При ошибке в середине файла вывода нет совсем."""
        path = self.write_file(b"def a = 1.0\ndef a = 2.0")
        _, out, _ = run_main(["--input", path])
        self.assertEqual(out, "")

    def test_no_arguments(self):
        """Без ключа --input программа сообщает об ошибке (код 2)."""
        code, out, err = run_main([])
        self.assertEqual((code, out), (2, ""))
        self.assertIn("--input", err)


if __name__ == "__main__":
    unittest.main()
