"""Тесты записи в формате TOML."""

import unittest

from toml_writer import format_string, format_value, to_toml


class NumberFormatTests(unittest.TestCase):
    """Запись чисел."""

    def test_simple_number(self):
        """Обычное число."""
        self.assertEqual(format_value(1.5), "1.5")

    def test_negative_number(self):
        """Отрицательное число."""
        self.assertEqual(format_value(-2.25), "-2.25")

    def test_whole_number_keeps_point(self):
        """Число с нулевой дробной частью остаётся вещественным."""
        self.assertEqual(format_value(100.0), "100.0")

    def test_zero(self):
        """Ноль и минус ноль."""
        self.assertEqual(format_value(0.0), "0.0")
        self.assertEqual(format_value(-0.0), "-0.0")

    def test_small_number(self):
        """Очень маленькое число записывается с порядком."""
        self.assertEqual(format_value(1e-07), "1e-07")


class StringFormatTests(unittest.TestCase):
    """Запись строк."""

    def test_simple_string(self):
        """Обычная строка."""
        self.assertEqual(format_string("abc"), '"abc"')

    def test_empty_string(self):
        """Пустая строка."""
        self.assertEqual(format_string(""), '""')

    def test_cyrillic(self):
        """Русские буквы не экранируются."""
        self.assertEqual(format_string("Привет"), '"Привет"')

    def test_backslash(self):
        """Обратная косая черта удваивается."""
        self.assertEqual(format_string("a\\b"), '"a\\\\b"')

    def test_newline_and_tab(self):
        """Перевод строки и табуляция."""
        self.assertEqual(format_string("a\nb\tc"), '"a\\nb\\tc"')

    def test_control_character(self):
        """Управляющий символ записывается кодом."""
        self.assertEqual(format_string("\x01"), '"\\u0001"')


class ArrayFormatTests(unittest.TestCase):
    """Запись массивов."""

    def test_empty_array(self):
        """Пустой массив."""
        self.assertEqual(format_value([]), "[]")

    def test_array(self):
        """Массив чисел."""
        self.assertEqual(format_value([1.5, 2.0]), "[1.5, 2.0]")

    def test_mixed_array(self):
        """Массив из значений разных видов."""
        self.assertEqual(format_value([1.5, "x"]), '[1.5, "x"]')

    def test_nested_array(self):
        """Вложенные массивы."""
        value = [[1.0, [2.0]], [], "a"]
        self.assertEqual(format_value(value), '[[1.0, [2.0]], [], "a"]')


class DocumentTests(unittest.TestCase):
    """Запись всего документа."""

    def test_empty_config(self):
        """Пустой словарь — пустой текст."""
        self.assertEqual(to_toml({}), "")

    def test_one_line_per_constant(self):
        """По одной строке на константу, порядок сохраняется."""
        text = to_toml({"b": 1.5, "a": "x", "c": [1.0]})
        self.assertEqual(text, 'b = 1.5\na = "x"\nc = [1.0]\n')


if __name__ == "__main__":
    unittest.main()
