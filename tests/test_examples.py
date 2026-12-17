"""Тесты трёх примеров конфигураций из папки examples."""

import os
import unittest

from translator import translate

try:
    import tomllib
except ImportError:
    tomllib = None

EXAMPLES_DIR = os.path.join(os.path.dirname(__file__), "..", "examples")
EXAMPLE_NAMES = ["server", "game", "lab"]


def read_example(name, extension):
    """Читает файл примера (.conf или .toml) в виде текста."""
    path = os.path.join(EXAMPLES_DIR, f"{name}.{extension}")
    with open(path, encoding="utf-8") as file:
        return file.read()


class ExampleTests(unittest.TestCase):
    """Результат перевода совпадает с эталонным файлом."""

    def test_translation_matches_expected(self):
        """Перевод каждого примера равен файлу .toml."""
        for name in EXAMPLE_NAMES:
            with self.subTest(example=name):
                result = translate(read_example(name, "conf"))
                self.assertEqual(result, read_example(name, "toml"))

    @unittest.skipIf(tomllib is None, "нужен Python 3.11+ (tomllib)")
    def test_result_is_valid_toml(self):
        """Результат читается настоящим парсером TOML."""
        for name in EXAMPLE_NAMES:
            with self.subTest(example=name):
                data = tomllib.loads(translate(read_example(name, "conf")))
                self.assertTrue(data)

    @unittest.skipIf(tomllib is None, "нужен Python 3.11+ (tomllib)")
    def test_server_values(self):
        """Проверка значений первого примера после чтения TOML."""
        data = tomllib.loads(translate(read_example("server", "conf")))
        self.assertEqual(data["servers"], ["example.org", "backup.example.org"])
        self.assertEqual(data["limits"], [[10.0, 20.0], [30.5, 60.0]])

    @unittest.skipIf(tomllib is None, "нужен Python 3.11+ (tomllib)")
    def test_lab_values(self):
        """Проверка значений третьего примера после чтения TOML."""
        data = tomllib.loads(translate(read_example("lab", "conf")))
        self.assertEqual(data["report"][0], "Titration")
        self.assertEqual(data["report"][1], data["readings"])
        self.assertEqual(data["report"][2], data["samples"])


if __name__ == "__main__":
    unittest.main()
