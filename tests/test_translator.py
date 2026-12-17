"""Тесты перевода целиком: от текста на учебном языке до TOML."""

import unittest

from errors import ConfigError
from translator import translate

try:
    import tomllib
except ImportError:
    tomllib = None


class TranslateTests(unittest.TestCase):
    """Проверка результата перевода."""

    def test_empty_text(self):
        """Пустой текст даёт пустой результат."""
        self.assertEqual(translate(""), "")

    def test_number(self):
        """Число."""
        self.assertEqual(translate("def a = 1.5"), "a = 1.5\n")

    def test_number_normalization(self):
        """Знак плюс и лишние нули убираются, TOML остаётся корректным."""
        self.assertEqual(translate("def a = +007.50"), "a = 7.5\n")

    def test_string(self):
        """Строка."""
        self.assertEqual(translate('def a = "Hello"'), 'a = "Hello"\n')

    def test_multiline_string_is_escaped(self):
        """Перевод строки внутри строки экранируется."""
        self.assertEqual(translate('def a = "x\ny"'), 'a = "x\\ny"\n')

    def test_array(self):
        """Массив."""
        text = translate('def a = [ 1.0; "x"; [ 2.0; [ ] ] ]')
        self.assertEqual(text, 'a = [1.0, "x", [2.0, []]]\n')

    def test_constant_substitution(self):
        """Константа подставляется в массив."""
        text = translate("def pi = 3.14\ndef pair = [ $pi$; $pi$ ]")
        self.assertEqual(text, "pi = 3.14\npair = [3.14, 3.14]\n")

    def test_nested_constants(self):
        """Константы внутри вложенных массивов и констант."""
        source = (
            'def name = "x"\n'
            "def inner = [ $name$; 1.0 ]\n"
            "def outer = [ [ $inner$ ]; $inner$ ]\n"
        )
        expected = (
            'name = "x"\n'
            'inner = ["x", 1.0]\n'
            'outer = [[["x", 1.0]], ["x", 1.0]]\n'
        )
        self.assertEqual(translate(source), expected)

    def test_comments_everywhere(self):
        """Комментарии в любом месте не попадают в результат."""
        source = (
            "{- начало\nфайла -}\n"
            "def a {- имя -} = [ 1.0; {- массив -} 2.0 ] {- конец -}\n"
        )
        self.assertEqual(translate(source), "a = [1.0, 2.0]\n")

    def test_error_has_line_number(self):
        """Ошибка содержит номер строки."""
        with self.assertRaises(ConfigError) as context:
            translate("def a = 1.0\n\ndef b = $c$")
        self.assertEqual(context.exception.line, 3)

    def test_lexer_error_is_reported(self):
        """Ошибки лексера доходят до вызывающего."""
        with self.assertRaises(ConfigError):
            translate("def a = 5")

    def test_parser_error_is_reported(self):
        """Ошибки парсера доходят до вызывающего."""
        with self.assertRaises(ConfigError):
            translate("def a = [ 1.0; ]")

    def test_nothing_printed_on_error(self):
        """При ошибке результат не возвращается."""
        with self.assertRaises(ConfigError):
            translate("def a = 1.0\ndef a = 2.0")


@unittest.skipIf(tomllib is None, "нужен Python 3.11+ (модуль tomllib)")
class RoundTripTests(unittest.TestCase):
    """Результат читается настоящим парсером TOML."""

    def test_round_trip(self):
        """Прочитанный TOML равен ожидаемым данным."""
        source = (
            'def a = 1.5\ndef s = "x\\y"\n'
            "def arr = [ $a$; [ -2.0; +3.0 ]; [ ] ]\n"
        )
        data = tomllib.loads(translate(source))
        self.assertEqual(
            data, {"a": 1.5, "s": "x\\y", "arr": [1.5, [-2.0, 3.0], []]}
        )

    def test_round_trip_special_strings(self):
        """Строки с переводами строк и русскими буквами."""
        data = tomllib.loads(translate('def a = "Привет\n\tмир"'))
        self.assertEqual(data["a"], "Привет\n\tмир")

    def test_round_trip_exponent(self):
        """Очень маленькие и очень большие числа."""
        source = "def a = 0.0000001 def b = 1" + "0" * 20 + ".5"
        data = tomllib.loads(translate(source))
        self.assertEqual(data["a"], 1e-07)
        self.assertEqual(data["b"], 1e20 + 0.5)


if __name__ == "__main__":
    unittest.main()
