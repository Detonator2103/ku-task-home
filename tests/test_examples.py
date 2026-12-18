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
    path = os.path.join(EXAMPLES_DIR, f"{name}.{extension}")
    with open(path, encoding="utf-8") as file:
        return file.read()


class ExampleTests(unittest.TestCase):
    def test_translation_matches_expected(self):
        for name in EXAMPLE_NAMES:
            with self.subTest(example=name):
                result = translate(read_example(name, "conf"))
                self.assertEqual(result, read_example(name, "toml"))

    @unittest.skipIf(tomllib is None, "нужен Python 3.11+ (tomllib)")
    def test_result_is_valid_toml(self):
        for name in EXAMPLE_NAMES:
            with self.subTest(example=name):
                data = tomllib.loads(translate(read_example(name, "conf")))
                self.assertTrue(data)

    @unittest.skipIf(tomllib is None, "нужен Python 3.11+ (tomllib)")
    def test_server_values(self):
        data = tomllib.loads(translate(read_example("server", "conf")))
        self.assertEqual(data["i1"], ["example.org", "backup.example.org"])
        self.assertEqual(data["i2"], [[10.0, 20.0], [30.5, 60.0]])
        self.assertEqual(list(data), ["i1", "i2", "i3"])

    @unittest.skipIf(tomllib is None, "нужен Python 3.11+ (tomllib)")
    def test_lab_values(self):
        data = tomllib.loads(translate(read_example("lab", "conf")))
        self.assertEqual(data, {
            "i1": 12.0,
            "i2": 15.0,
            "i3": [
                "Titration",
                [21.5, 22.1, 21.8],
                [[0.1, 0.2], [0.3, 0.4], [0.5, 0.6]],
            ],
        })


if __name__ == "__main__":
    unittest.main()
