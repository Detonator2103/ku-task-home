import unittest

from errors import ConfigError
from lexer import tokenize


def kinds(text):
    return [token.kind for token in tokenize(text)][:-1]


def texts(text):
    return [token.text for token in tokenize(text)][:-1]


class NumberTests(unittest.TestCase):
    def test_plain_number(self):
        self.assertEqual(kinds("1.5"), ["NUMBER"])
        self.assertEqual(texts("1.5"), ["1.5"])

    def test_signed_numbers(self):
        self.assertEqual(texts("+1.5 -2.25"), ["+1.5", "-2.25"])
        self.assertEqual(kinds("+1.5 -2.25"), ["NUMBER", "NUMBER"])

    def test_many_digits(self):
        self.assertEqual(texts("007.500"), ["007.500"])

    def test_integer_is_error(self):
        with self.assertRaises(ConfigError) as context:
            tokenize("5")
        self.assertIn("неверное число", str(context.exception))

    def test_missing_fraction(self):
        with self.assertRaises(ConfigError):
            tokenize("5.")

    def test_missing_integer_part(self):
        with self.assertRaises(ConfigError):
            tokenize(".5")

    def test_lonely_sign(self):
        with self.assertRaises(ConfigError):
            tokenize("- 1.5")


class StringTests(unittest.TestCase):
    def test_simple_string(self):
        self.assertEqual(kinds('"Это строка"'), ["STRING"])
        self.assertEqual(texts('"Это строка"'), ['"Это строка"'])

    def test_empty_string(self):
        self.assertEqual(texts('""'), ['""'])

    def test_special_symbols_inside(self):
        text = '"def = [a; b] $c$ {- x -}"'
        self.assertEqual(kinds(text), ["STRING"])

    def test_multiline_string(self):
        tokens = tokenize('"a\nb" 1.0')
        self.assertEqual(tokens[0].kind, "STRING")
        self.assertEqual(tokens[1].line, 2)

    def test_unterminated_string(self):
        with self.assertRaises(ConfigError) as context:
            tokenize('"abc')
        self.assertIn("не закрыта строка", str(context.exception))


class NameTests(unittest.TestCase):
    def test_keyword_def(self):
        self.assertEqual(kinds("def"), ["DEF"])

    def test_names(self):
        self.assertEqual(kinds("abc xyz"), ["NAME", "NAME"])

    def test_name_starting_with_def(self):
        self.assertEqual(kinds("define"), ["NAME"])

    def test_uppercase_is_error(self):
        with self.assertRaises(ConfigError) as context:
            tokenize("Abc")
        self.assertIn("неожиданный символ 'A'", str(context.exception))

    def test_digit_in_name_is_error(self):
        with self.assertRaises(ConfigError):
            tokenize("abc1")

    def test_underscore_is_error(self):
        with self.assertRaises(ConfigError):
            tokenize("my_name")


class ConstantTests(unittest.TestCase):
    def test_constant(self):
        self.assertEqual(kinds("$abc$"), ["CONST"])
        self.assertEqual(texts("$abc$"), ["$abc$"])

    def test_two_constants_in_a_row(self):
        self.assertEqual(kinds("$a$$b$"), ["CONST", "CONST"])

    def test_not_closed(self):
        with self.assertRaises(ConfigError) as context:
            tokenize("$abc")
        self.assertIn("неверная константа", str(context.exception))

    def test_uppercase_name(self):
        with self.assertRaises(ConfigError):
            tokenize("$ABC$")

    def test_empty_name(self):
        with self.assertRaises(ConfigError):
            tokenize("$$")


class SymbolTests(unittest.TestCase):
    def test_symbols(self):
        self.assertEqual(
            kinds("= [ ] ;"),
            ["EQUALS", "LBRACKET", "RBRACKET", "SEMICOLON"],
        )

    def test_symbols_without_spaces(self):
        self.assertEqual(
            kinds("[1.0;2.0]"),
            ["LBRACKET", "NUMBER", "SEMICOLON", "NUMBER", "RBRACKET"],
        )


class CommentTests(unittest.TestCase):
    def test_comment_is_skipped(self):
        self.assertEqual(kinds("{- комментарий -}"), [])

    def test_multiline_comment(self):
        self.assertEqual(kinds("{-\nпервая\nвторая\n-} 1.5"), ["NUMBER"])

    def test_empty_comment(self):
        self.assertEqual(kinds("{--}"), [])

    def test_comment_between_tokens(self):
        self.assertEqual(
            kinds("def {- имя -} a {- знак -} = 1.0"),
            ["DEF", "NAME", "EQUALS", "NUMBER"],
        )

    def test_comment_inside_array(self):
        self.assertEqual(
            kinds("[ 1.0; {- второе -} 2.0 ]"),
            ["LBRACKET", "NUMBER", "SEMICOLON", "NUMBER", "RBRACKET"],
        )

    def test_several_comments(self):
        self.assertEqual(kinds("{- a -}{- b -} 1.0 {- c -}"), ["NUMBER"])

    def test_comments_do_not_nest(self):
        with self.assertRaises(ConfigError):
            tokenize("{- {- внутри -} -}")

    def test_comment_marks_inside_string(self):
        self.assertEqual(kinds('"{- не комментарий -}"'), ["STRING"])

    def test_unterminated_comment(self):
        with self.assertRaises(ConfigError) as context:
            tokenize("1.0\n{- забыли закрыть")
        self.assertIn("не закрыт комментарий", str(context.exception))
        self.assertIn("строка 2", str(context.exception))

    def test_closing_mark_alone(self):
        with self.assertRaises(ConfigError):
            tokenize("-}")


class LineNumberTests(unittest.TestCase):
    def test_token_lines(self):
        tokens = tokenize("def\n{- a\nb -}\nx")
        self.assertEqual([token.line for token in tokens], [1, 4, 4])

    def test_eof_token(self):
        tokens = tokenize("a\n")
        self.assertEqual(tokens[-1].kind, "EOF")
        self.assertEqual(tokens[-1].line, 2)

    def test_empty_text(self):
        self.assertEqual(kinds(""), [])
        self.assertEqual(len(tokenize("")), 1)

    def test_error_line(self):
        with self.assertRaises(ConfigError) as context:
            tokenize("def\n\n  @")
        self.assertEqual(context.exception.line, 3)


if __name__ == "__main__":
    unittest.main()
