import unittest

from config_parser import parse
from errors import ConfigError
from lexer import tokenize


def parse_text(text):
    return parse(tokenize(text))


def error_text(text):
    try:
        parse_text(text)
    except ConfigError as error:
        return str(error)
    raise AssertionError("ожидалась ошибка, но её не было")


class ValueTests(unittest.TestCase):
    def test_empty_text(self):
        self.assertEqual(parse_text(""), {})

    def test_only_comments(self):
        self.assertEqual(parse_text("{- a -} {- b -}"), {})

    def test_number(self):
        self.assertEqual(parse_text("def a = 1.5"), {"a": 1.5})

    def test_signed_numbers(self):
        config = parse_text("def a = +1.5 def b = -2.25")
        self.assertEqual(config, {"a": 1.5, "b": -2.25})

    def test_string(self):
        self.assertEqual(parse_text('def a = "Привет"'), {"a": "Привет"})

    def test_empty_string(self):
        self.assertEqual(parse_text('def a = ""'), {"a": ""})

    def test_array(self):
        config = parse_text('def a = [ 1.0; "x"; 2.5 ]')
        self.assertEqual(config, {"a": [1.0, "x", 2.5]})

    def test_empty_array(self):
        self.assertEqual(parse_text("def a = []"), {"a": []})

    def test_single_item_array(self):
        self.assertEqual(parse_text("def a = [ 1.0 ]"), {"a": [1.0]})

    def test_nested_arrays(self):
        config = parse_text("def a = [ [ 1.0; 2.0 ]; [ ]; [ [ 3.0 ] ] ]")
        self.assertEqual(config, {"a": [[1.0, 2.0], [], [[3.0]]]})

    def test_definitions_order(self):
        config = parse_text("def b = 1.0 def a = 2.0 def c = 3.0")
        self.assertEqual(list(config), ["b", "a", "c"])

    def test_no_separator_between_definitions(self):
        config = parse_text("def a = 1.0\n\ndef b = 2.0 def c = 3.0")
        self.assertEqual(len(config), 3)


class ConstantTests(unittest.TestCase):
    def test_number_constant(self):
        config = parse_text("def a = 1.5 def b = $a$")
        self.assertEqual(config["b"], 1.5)

    def test_string_constant(self):
        config = parse_text('def a = "x" def b = $a$')
        self.assertEqual(config["b"], "x")

    def test_array_constant(self):
        config = parse_text("def a = [ 1.0; 2.0 ] def b = $a$")
        self.assertEqual(config["b"], [1.0, 2.0])

    def test_constant_inside_array(self):
        config = parse_text('def a = 1.5 def b = [ $a$; "x"; $a$ ]')
        self.assertEqual(config["b"], [1.5, "x", 1.5])

    def test_constant_in_nested_array(self):
        config = parse_text("def a = 1.5 def b = [ [ [ $a$ ] ] ]")
        self.assertEqual(config["b"], [[[1.5]]])

    def test_array_constant_inside_array(self):
        config = parse_text("def a = [ 1.0 ] def b = [ $a$; $a$ ]")
        self.assertEqual(config["b"], [[1.0], [1.0]])

    def test_chain_of_constants(self):
        text = "def a = 1.0 def b = [ $a$ ] def c = [ $b$; $a$ ]"
        self.assertEqual(parse_text(text)["c"], [[1.0], 1.0])

    def test_constant_keeps_its_value(self):
        config = parse_text("def a = 1.0 def b = $a$")
        self.assertEqual(list(config), ["a", "b"])

    def test_comment_inside_definition(self):
        config = parse_text("def {- имя -} a = {- значение -} 1.0")
        self.assertEqual(config, {"a": 1.0})


class ErrorTests(unittest.TestCase):
    def test_redefinition(self):
        message = error_text("def a = 1.0\ndef a = 2.0")
        self.assertIn("строка 2", message)
        self.assertIn("уже определена", message)

    def test_undefined_constant(self):
        message = error_text("def a = $b$")
        self.assertIn("константа 'b' не определена", message)

    def test_use_before_definition(self):
        message = error_text("def a = $b$\ndef b = 1.0")
        self.assertIn("не определена", message)

    def test_self_reference(self):
        message = error_text("def a = [ $a$ ]")
        self.assertIn("не определена", message)

    def test_undefined_inside_array(self):
        message = error_text("def a = [ [ $x$ ] ]")
        self.assertIn("'x'", message)

    def test_missing_def(self):
        message = error_text("a = 1.0")
        self.assertIn("ожидалось 'def'", message)

    def test_value_without_def(self):
        message = error_text("1.5")
        self.assertIn("ожидалось 'def', получено число 1.5", message)

    def test_missing_name(self):
        message = error_text("def = 1.0")
        self.assertIn("ожидалось имя", message)

    def test_def_as_name(self):
        message = error_text("def def = 1.0")
        self.assertIn("ожидалось имя", message)

    def test_missing_equals(self):
        message = error_text("def a 1.0")
        self.assertIn("ожидалось '='", message)

    def test_missing_value_at_end(self):
        message = error_text("def a =")
        self.assertIn("ожидалось значение, получено конец файла", message)

    def test_missing_value_before_next_def(self):
        message = error_text("def a =\ndef b = 1.0")
        self.assertIn("строка 2", message)
        self.assertIn("ожидалось значение", message)

    def test_trailing_semicolon(self):
        message = error_text("def a = [ 1.0; ]")
        self.assertIn("ожидалось значение, получено ']'", message)

    def test_leading_semicolon(self):
        message = error_text("def a = [ ; 1.0 ]")
        self.assertIn("ожидалось значение", message)

    def test_missing_semicolon(self):
        message = error_text("def a = [ 1.0 2.0 ]")
        self.assertIn("ожидалось ']'", message)

    def test_unclosed_array(self):
        message = error_text("def a = [ 1.0; 2.0")
        self.assertIn("ожидалось ']', получено конец файла", message)

    def test_unclosed_nested_array(self):
        message = error_text("def a = [ [ 1.0 ]")
        self.assertIn("ожидалось ']'", message)

    def test_extra_bracket(self):
        message = error_text("def a = [ 1.0 ] ]")
        self.assertIn("ожидалось 'def', получено ']'", message)

    def test_number_too_large(self):
        message = error_text("def a = 1" + "0" * 400 + ".0")
        self.assertIn("число слишком велико", message)


if __name__ == "__main__":
    unittest.main()
