import unittest

from errors import ConfigError
from translator import translate

try:
    import tomllib
except ImportError:
    tomllib = None


class TranslateTests(unittest.TestCase):
    def test_empty_text(self):
        self.assertEqual(translate(""), "")

    def test_number(self):
        self.assertEqual(translate("1.5"), "i1 = 1.5\n")

    def test_number_normalization(self):
        self.assertEqual(translate("+007.50"), "i1 = 7.5\n")

    def test_string(self):
        self.assertEqual(translate('"Hello"'), 'i1 = "Hello"\n')

    def test_multiline_string_is_escaped(self):
        self.assertEqual(translate('"x\ny"'), 'i1 = "x\\ny"\n')

    def test_array(self):
        text = translate('[ 1.0; "x"; [ 2.0; [ ] ] ]')
        self.assertEqual(text, 'i1 = [1.0, "x", [2.0, []]]\n')

    def test_constant_substitution(self):
        text = translate("def pi = 3.14\ndef pair = [ $pi$; $pi$ ]\n$pair$")
        self.assertEqual(text, "i1 = [3.14, 3.14]\n")

    def test_nested_constants(self):
        source = (
            'def name = "x"\n'
            "def inner = [ $name$; 1.0 ]\n"
            "def outer = [ [ $inner$ ]; $inner$ ]\n"
            "$outer$\n"
        )
        expected = (
            'i1 = [[["x", 1.0]], ["x", 1.0]]\n'
        )
        self.assertEqual(translate(source), expected)

    def test_forward_reference_and_only_regular_values_are_emitted(self):
        source = 'def report = [ $experiment$; $readings$ ]\n$report$\ndef readings = [ 21.5; 22.1 ]\ndef experiment = "Titration"'
        self.assertEqual(
            translate(source),
            'i1 = ["Titration", [21.5, 22.1]]\n',
        )

    def test_constants_without_regular_values_produce_empty_output(self):
        self.assertEqual(translate('def internal = 1.0 def alias = $internal$'), "")

    def test_comments_everywhere(self):
        source = (
            "{- начало\nфайла -}\n"
            "def a {- имя -} = [ 1.0; {- массив -} 2.0 ] {- конец -}\n$a$\n"
        )
        self.assertEqual(translate(source), "i1 = [1.0, 2.0]\n")

    def test_error_has_line_number(self):
        with self.assertRaises(ConfigError) as context:
            translate("def a = 1.0\n\ndef b = $c$")
        self.assertEqual(context.exception.line, 3)

    def test_lexer_error_is_reported(self):
        with self.assertRaises(ConfigError):
            translate("def a = 5")

    def test_parser_error_is_reported(self):
        with self.assertRaises(ConfigError):
            translate("def a = [ 1.0; ]")

    def test_nothing_printed_on_error(self):
        with self.assertRaises(ConfigError):
            translate("def a = 1.0\ndef a = 2.0")


@unittest.skipIf(tomllib is None, "нужен Python 3.11+ (модуль tomllib)")
class RoundTripTests(unittest.TestCase):
    def test_round_trip(self):
        source = (
            'def a = 1.5\ndef s = "x\\y"\n'
            "def arr = [ $a$; [ -2.0; +3.0 ]; [ ] ]\n"
            "$arr$\n"
        )
        data = tomllib.loads(translate(source))
        self.assertEqual(
            data, {"i1": [1.5, [-2.0, 3.0], []]}
        )

    def test_round_trip_special_strings(self):
        data = tomllib.loads(translate('def a = "Привет\n\tмир"\n$a$'))
        self.assertEqual(data["i1"], "Привет\n\tмир")

    def test_round_trip_exponent(self):
        source = "def a = 0.0000001 def b = 1" + "0" * 20 + ".5\n$a$ $b$"
        data = tomllib.loads(translate(source))
        self.assertEqual(data["i1"], 1e-07)
        self.assertEqual(data["i2"], 1e20 + 0.5)


if __name__ == "__main__":
    unittest.main()
