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
        self.assertEqual(parse_text(""), [])

    def test_only_comments(self):
        self.assertEqual(parse_text("{- a -} {- b -}"), [])

    def test_plain_number(self):
        self.assertEqual(parse_text("1.5"), [1.5])

    def test_signed_numbers(self):
        self.assertEqual(parse_text("+1.5 -2.25"), [1.5, -2.25])

    def test_string(self):
        self.assertEqual(parse_text('"Привет"'), ["Привет"])

    def test_empty_string(self):
        self.assertEqual(parse_text('""'), [""])

    def test_array(self):
        self.assertEqual(parse_text('[ 1.0; "x"; 2.5 ]'), [[1.0, "x", 2.5]])

    def test_empty_array(self):
        self.assertEqual(parse_text("[]"), [[]])

    def test_single_item_array(self):
        self.assertEqual(parse_text("[ 1.0 ]"), [[1.0]])

    def test_nested_arrays(self):
        self.assertEqual(
            parse_text("[ [ 1.0; 2.0 ]; [ ]; [ [ 3.0 ] ] ]"),
            [[[1.0, 2.0], [], [[3.0]]]],
        )

    def test_multiple_top_level_values_keep_order(self):
        self.assertEqual(parse_text('1.0 "x" [ 2.0 ]'), [1.0, "x", [2.0]])

    def test_definitions_are_not_output_values(self):
        self.assertEqual(parse_text('def a = 1.0 def b = "x"'), [])

    def test_definitions_can_be_mixed_with_values(self):
        self.assertEqual(
            parse_text('def a = 1.0\n2.0\ndef b = $a$\n$b$'),
            [2.0, 1.0],
        )


class ConstantTests(unittest.TestCase):
    def test_number_constant_substitution(self):
        self.assertEqual(parse_text("def a = 1.5\n$a$"), [1.5])

    def test_string_constant_substitution(self):
        self.assertEqual(parse_text('def a = "x"\n$a$'), ["x"])

    def test_array_constant_substitution(self):
        self.assertEqual(parse_text("def a = [ 1.0; 2.0 ]\n$a$"), [[1.0, 2.0]])

    def test_constant_inside_array(self):
        self.assertEqual(
            parse_text('def a = 1.5\n[ $a$; "x"; $a$ ]'),
            [[1.5, "x", 1.5]],
        )

    def test_constant_in_nested_array(self):
        self.assertEqual(parse_text("def a = 1.5\n[ [ [ $a$ ] ] ]"), [[[[1.5]]]])

    def test_array_constant_inside_array(self):
        self.assertEqual(
            parse_text("def a = [ 1.0 ]\n[ $a$; $a$ ]"),
            [[[1.0], [1.0]]],
        )

    def test_chain_of_constants(self):
        text = "def a = 1.0 def b = [ $a$ ] def c = [ $b$; $a$ ]\n$c$"
        self.assertEqual(parse_text(text), [[[1.0], 1.0]])

    def test_forward_reference(self):
        self.assertEqual(parse_text("$later$\ndef later = 4.5"), [4.5])

    def test_forward_reference_in_array(self):
        text = "[ $first$; $second$ ]\ndef first = $second$\ndef second = 7.0"
        self.assertEqual(parse_text(text), [[7.0, 7.0]])

    def test_forward_reference_chain(self):
        text = "def first = $second$\ndef second = $third$\ndef third = 9.0\n$first$"
        self.assertEqual(parse_text(text), [9.0])

    def test_forward_reference_inside_definition_array(self):
        text = "def result = [ $later$; [ $last$ ] ]\ndef last = 2.0\ndef later = 1.0\n$result$"
        self.assertEqual(parse_text(text), [[1.0, [2.0]]])

    def test_definitions_do_not_become_output_even_if_unused(self):
        self.assertEqual(parse_text("def hidden = 1.0\n2.0"), [2.0])

    def test_comment_inside_definition(self):
        self.assertEqual(parse_text("def a {- имя -} = {- значение -} 1.0\n$a$"), [1.0])

    def test_long_dependency_chain_does_not_recurse(self):
        count = 1200
        names = ["a" * (i + 1) for i in range(count + 1)]
        definitions = [
            f"def {names[i]} = ${names[i + 1]}$" for i in range(count)
        ]
        definitions.append(f"def {names[count]} = 42.0")
        source = "\n".join(definitions + [f"${names[0]}$"])
        self.assertEqual(parse_text(source), [42.0])


class ErrorTests(unittest.TestCase):
    def test_redefinition(self):
        message = error_text("def a = 1.0\ndef a = 2.0")
        self.assertIn("строка 2", message)
        self.assertIn("уже определена", message)

    def test_undefined_constant(self):
        message = error_text("$missing$")
        self.assertIn("константа 'missing' не определена", message)

    def test_undefined_constant_in_unused_definition(self):
        message = error_text("def a = $missing$")
        self.assertIn("константа 'missing' не определена", message)

    def test_self_reference_is_cycle(self):
        message = error_text("def a = [ $a$ ]")
        self.assertIn("циклическая зависимость", message)

    def test_two_constant_cycle(self):
        message = error_text("def a = $b$\ndef b = $a$")
        self.assertIn("циклическая зависимость", message)

    def test_longer_constant_cycle(self):
        message = error_text("def a = $b$\ndef b = $c$\ndef c = $a$")
        self.assertIn("циклическая зависимость", message)

    def test_undefined_inside_array(self):
        message = error_text("[ [ $x$ ] ]")
        self.assertIn("'x'", message)

    def test_missing_def(self):
        message = error_text("a = 1.0")
        self.assertIn("ожидалось значение", message)

    def test_missing_value_at_end(self):
        message = error_text("def a =")
        self.assertIn("ожидалось значение, получено конец файла", message)

    def test_missing_value_before_next_def(self):
        message = error_text("def a =\ndef b = 1.0")
        self.assertIn("строка 2", message)
        self.assertIn("ожидалось значение", message)

    def test_trailing_semicolon(self):
        message = error_text("[ 1.0; ]")
        self.assertIn("ожидалось значение, получено ']'", message)

    def test_leading_semicolon(self):
        message = error_text("[ ; 1.0 ]")
        self.assertIn("ожидалось значение", message)

    def test_missing_semicolon(self):
        message = error_text("[ 1.0 2.0 ]")
        self.assertIn("ожидалось ']'", message)

    def test_unclosed_array(self):
        message = error_text("[ 1.0; 2.0")
        self.assertIn("ожидалось ']', получено конец файла", message)

    def test_unclosed_nested_array(self):
        message = error_text("[ [ 1.0 ]")
        self.assertIn("ожидалось ']'", message)

    def test_extra_bracket(self):
        message = error_text("[ 1.0 ] ]")
        self.assertIn("получено ']'", message)

    def test_number_too_large(self):
        message = error_text("1" + "0" * 400 + ".0")
        self.assertIn("число слишком велико", message)


if __name__ == "__main__":
    unittest.main()
