"""Тесты лексера: числа, строки, имена, константы, комментарии, ошибки."""

import unittest

from errors import ConfigError
from lexer import tokenize


def kinds(text):
    """Возвращает виды токенов (без EOF) для текста."""
    return [token.kind for token in tokenize(text)][:-1]


def texts(text):
    """Возвращает тексты токенов (без EOF) для текста."""
    return [token.text for token in tokenize(text)][:-1]


class NumberTests(unittest.TestCase):
    """Числа вида [+-]?\\d+\\.\\d+."""

    def test_plain_number(self):
        """Число без знака."""
        self.assertEqual(kinds("1.5"), ["NUMBER"])
        self.assertEqual(texts("1.5"), ["1.5"])

    def test_signed_numbers(self):
        """Числа со знаком плюс и минус."""
        self.assertEqual(texts("+1.5 -2.25"), ["+1.5", "-2.25"])
        self.assertEqual(kinds("+1.5 -2.25"), ["NUMBER", "NUMBER"])

    def test_many_digits(self):
        """Ведущие и конечные нули сохраняются в токене."""
        self.assertEqual(texts("007.500"), ["007.500"])

    def test_integer_is_error(self):
        """Целое число без точки — ошибка."""
        with self.assertRaises(ConfigError) as context:
            tokenize("5")
        self.assertIn("неверное число", str(context.exception))

    def test_missing_fraction(self):
        """Число без дробной части — ошибка."""
        with self.assertRaises(ConfigError):
            tokenize("5.")

    def test_missing_integer_part(self):
        """Число без целой части — ошибка."""
        with self.assertRaises(ConfigError):
            tokenize(".5")

    def test_lonely_sign(self):
        """Знак без числа — ошибка."""
        with self.assertRaises(ConfigError):
            tokenize("- 1.5")


class StringTests(unittest.TestCase):
    """Строки в двойных кавычках."""

    def test_simple_string(self):
        """Обычная строка."""
        self.assertEqual(kinds('"Это строка"'), ["STRING"])
        self.assertEqual(texts('"Это строка"'), ['"Это строка"'])

    def test_empty_string(self):
        """Пустая строка."""
        self.assertEqual(texts('""'), ['""'])

    def test_special_symbols_inside(self):
        """Служебные символы внутри строки остаются текстом."""
        text = '"def = [a; b] $c$ {- x -}"'
        self.assertEqual(kinds(text), ["STRING"])

    def test_multiline_string(self):
        """Строка может занимать несколько строк."""
        tokens = tokenize('"a\nb" 1.0')
        self.assertEqual(tokens[0].kind, "STRING")
        self.assertEqual(tokens[1].line, 2)

    def test_unterminated_string(self):
        """Незакрытая строка — ошибка."""
        with self.assertRaises(ConfigError) as context:
            tokenize('"abc')
        self.assertIn("не закрыта строка", str(context.exception))


class NameTests(unittest.TestCase):
    """Имена [a-z]+ и ключевое слово def."""

    def test_keyword_def(self):
        """Слово def — отдельный вид токена."""
        self.assertEqual(kinds("def"), ["DEF"])

    def test_names(self):
        """Имена из строчных латинских букв."""
        self.assertEqual(kinds("abc xyz"), ["NAME", "NAME"])

    def test_name_starting_with_def(self):
        """Имя, которое начинается с def, остаётся именем."""
        self.assertEqual(kinds("define"), ["NAME"])

    def test_uppercase_is_error(self):
        """Заглавные буквы в имени недопустимы."""
        with self.assertRaises(ConfigError) as context:
            tokenize("Abc")
        self.assertIn("неожиданный символ 'A'", str(context.exception))

    def test_digit_in_name_is_error(self):
        """Цифры в имени недопустимы."""
        with self.assertRaises(ConfigError):
            tokenize("abc1")

    def test_underscore_is_error(self):
        """Подчёркивание в имени недопустимо."""
        with self.assertRaises(ConfigError):
            tokenize("my_name")


class ConstantTests(unittest.TestCase):
    """Вычисление константы $имя$."""

    def test_constant(self):
        """Обычная константа."""
        self.assertEqual(kinds("$abc$"), ["CONST"])
        self.assertEqual(texts("$abc$"), ["$abc$"])

    def test_two_constants_in_a_row(self):
        """Две константы подряд."""
        self.assertEqual(kinds("$a$$b$"), ["CONST", "CONST"])

    def test_not_closed(self):
        """Константа без закрывающего знака — ошибка."""
        with self.assertRaises(ConfigError) as context:
            tokenize("$abc")
        self.assertIn("неверная константа", str(context.exception))

    def test_uppercase_name(self):
        """Заглавные буквы в имени константы недопустимы."""
        with self.assertRaises(ConfigError):
            tokenize("$ABC$")

    def test_empty_name(self):
        """Пустое имя константы недопустимо."""
        with self.assertRaises(ConfigError):
            tokenize("$$")


class SymbolTests(unittest.TestCase):
    """Символы = [ ] ;"""

    def test_symbols(self):
        """Каждый символ — отдельный токен."""
        self.assertEqual(
            kinds("= [ ] ;"),
            ["EQUALS", "LBRACKET", "RBRACKET", "SEMICOLON"],
        )

    def test_symbols_without_spaces(self):
        """Пробелы между символами не обязательны."""
        self.assertEqual(
            kinds("[1.0;2.0]"),
            ["LBRACKET", "NUMBER", "SEMICOLON", "NUMBER", "RBRACKET"],
        )


class CommentTests(unittest.TestCase):
    """Многострочные комментарии {- ... -}."""

    def test_comment_is_skipped(self):
        """Комментарий не даёт токенов."""
        self.assertEqual(kinds("{- комментарий -}"), [])

    def test_multiline_comment(self):
        """Комментарий на нескольких строках."""
        self.assertEqual(kinds("{-\nпервая\nвторая\n-} 1.5"), ["NUMBER"])

    def test_empty_comment(self):
        """Пустой комментарий."""
        self.assertEqual(kinds("{--}"), [])

    def test_comment_between_tokens(self):
        """Комментарий между токенами."""
        self.assertEqual(
            kinds("def {- имя -} a {- знак -} = 1.0"),
            ["DEF", "NAME", "EQUALS", "NUMBER"],
        )

    def test_comment_inside_array(self):
        """Комментарий внутри массива."""
        self.assertEqual(
            kinds("[ 1.0; {- второе -} 2.0 ]"),
            ["LBRACKET", "NUMBER", "SEMICOLON", "NUMBER", "RBRACKET"],
        )

    def test_several_comments(self):
        """Несколько комментариев подряд."""
        self.assertEqual(kinds("{- a -}{- b -} 1.0 {- c -}"), ["NUMBER"])

    def test_comments_do_not_nest(self):
        """Комментарий заканчивается на первом -}."""
        with self.assertRaises(ConfigError):
            tokenize("{- {- внутри -} -}")

    def test_comment_marks_inside_string(self):
        """Знаки комментария внутри строки — обычный текст."""
        self.assertEqual(kinds('"{- не комментарий -}"'), ["STRING"])

    def test_unterminated_comment(self):
        """Незакрытый комментарий — ошибка."""
        with self.assertRaises(ConfigError) as context:
            tokenize("1.0\n{- забыли закрыть")
        self.assertIn("не закрыт комментарий", str(context.exception))
        self.assertIn("строка 2", str(context.exception))

    def test_closing_mark_alone(self):
        """Закрывающий знак без начала — ошибка."""
        with self.assertRaises(ConfigError):
            tokenize("-}")


class LineNumberTests(unittest.TestCase):
    """Номера строк в токенах и ошибках."""

    def test_token_lines(self):
        """Токены знают свою строку, комментарии учитываются."""
        tokens = tokenize("def\n{- a\nb -}\nx")
        self.assertEqual([token.line for token in tokens], [1, 4, 4])

    def test_eof_token(self):
        """Последний токен — EOF."""
        tokens = tokenize("a\n")
        self.assertEqual(tokens[-1].kind, "EOF")
        self.assertEqual(tokens[-1].line, 2)

    def test_empty_text(self):
        """Пустой текст даёт только EOF."""
        self.assertEqual(kinds(""), [])
        self.assertEqual(len(tokenize("")), 1)

    def test_error_line(self):
        """В ошибке указана строка с неверным символом."""
        with self.assertRaises(ConfigError) as context:
            tokenize("def\n\n  @")
        self.assertEqual(context.exception.line, 3)


if __name__ == "__main__":
    unittest.main()
