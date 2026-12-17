import unittest

from toml_writer import format_string, format_value, to_toml


class NumberFormatTests(unittest.TestCase):
    def test_simple_number(self):
        self.assertEqual(format_value(1.5), "1.5")

    def test_negative_number(self):
        self.assertEqual(format_value(-2.25), "-2.25")

    def test_whole_number_keeps_point(self):
        self.assertEqual(format_value(100.0), "100.0")

    def test_zero(self):
        self.assertEqual(format_value(0.0), "0.0")
        self.assertEqual(format_value(-0.0), "-0.0")

    def test_small_number(self):
        self.assertEqual(format_value(1e-07), "1e-07")


class StringFormatTests(unittest.TestCase):
    def test_simple_string(self):
        self.assertEqual(format_string("abc"), '"abc"')

    def test_empty_string(self):
        self.assertEqual(format_string(""), '""')

    def test_cyrillic(self):
        self.assertEqual(format_string("Привет"), '"Привет"')

    def test_backslash(self):
        self.assertEqual(format_string("a\\b"), '"a\\\\b"')

    def test_newline_and_tab(self):
        self.assertEqual(format_string("a\nb\tc"), '"a\\nb\\tc"')

    def test_control_character(self):
        self.assertEqual(format_string("\x01"), '"\\u0001"')


class ArrayFormatTests(unittest.TestCase):
    def test_empty_array(self):
        self.assertEqual(format_value([]), "[]")

    def test_array(self):
        self.assertEqual(format_value([1.5, 2.0]), "[1.5, 2.0]")

    def test_mixed_array(self):
        self.assertEqual(format_value([1.5, "x"]), '[1.5, "x"]')

    def test_nested_array(self):
        value = [[1.0, [2.0]], [], "a"]
        self.assertEqual(format_value(value), '[[1.0, [2.0]], [], "a"]')


class DocumentTests(unittest.TestCase):
    def test_empty_config(self):
        self.assertEqual(to_toml({}), "")

    def test_one_line_per_constant(self):
        text = to_toml({"b": 1.5, "a": "x", "c": [1.0]})
        self.assertEqual(text, 'b = 1.5\na = "x"\nc = [1.0]\n')


if __name__ == "__main__":
    unittest.main()
