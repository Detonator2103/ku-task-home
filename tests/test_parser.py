"""Тесты парсера: определения, массивы, константы и ошибки."""

import unittest

from config_parser import parse
from errors import ConfigError
from lexer import tokenize


def parse_text(text):
    """Разбирает текст и возвращает словарь констант."""
    return parse(tokenize(text))


def error_text(text):
    """Возвращает текст ошибки, которую даёт разбор text."""
    try:
        parse_text(text)
    except ConfigError as error:
        return str(error)
    raise AssertionError("ожидалась ошибка, но её не было")


class ValueTests(unittest.TestCase):
    """Значения: числа, строки, массивы."""

    def test_empty_text(self):
        """Пустой текст — пустой результат."""
        self.assertEqual(parse_text(""), {})

    def test_only_comments(self):
        """Текст из одних комментариев — пустой результат."""
        self.assertEqual(parse_text("{- a -} {- b -}"), {})

    def test_number(self):
        """Определение числа."""
        self.assertEqual(parse_text("def a = 1.5"), {"a": 1.5})

    def test_signed_numbers(self):
        """Числа со знаком."""
        config = parse_text("def a = +1.5 def b = -2.25")
        self.assertEqual(config, {"a": 1.5, "b": -2.25})

    def test_string(self):
        """Определение строки."""
        self.assertEqual(parse_text('def a = "Привет"'), {"a": "Привет"})

    def test_empty_string(self):
        """Пустая строка."""
        self.assertEqual(parse_text('def a = ""'), {"a": ""})

    def test_array(self):
        """Массив из значений разных видов."""
        config = parse_text('def a = [ 1.0; "x"; 2.5 ]')
        self.assertEqual(config, {"a": [1.0, "x", 2.5]})

    def test_empty_array(self):
        """Пустой массив."""
        self.assertEqual(parse_text("def a = []"), {"a": []})

    def test_single_item_array(self):
        """Массив из одного элемента."""
        self.assertEqual(parse_text("def a = [ 1.0 ]"), {"a": [1.0]})

    def test_nested_arrays(self):
        """Вложенные массивы."""
        config = parse_text("def a = [ [ 1.0; 2.0 ]; [ ]; [ [ 3.0 ] ] ]")
        self.assertEqual(config, {"a": [[1.0, 2.0], [], [[3.0]]]})

    def test_definitions_order(self):
        """Порядок определений сохраняется."""
        config = parse_text("def b = 1.0 def a = 2.0 def c = 3.0")
        self.assertEqual(list(config), ["b", "a", "c"])

    def test_no_separator_between_definitions(self):
        """Определения можно писать в одну строку и в несколько."""
        config = parse_text("def a = 1.0\n\ndef b = 2.0 def c = 3.0")
        self.assertEqual(len(config), 3)


class ConstantTests(unittest.TestCase):
    """Константы: def имя = значение и $имя$."""

    def test_number_constant(self):
        """Константа-число подставляется в другое определение."""
        config = parse_text("def a = 1.5 def b = $a$")
        self.assertEqual(config["b"], 1.5)

    def test_string_constant(self):
        """Константа-строка."""
        config = parse_text('def a = "x" def b = $a$')
        self.assertEqual(config["b"], "x")

    def test_array_constant(self):
        """Константа-массив."""
        config = parse_text("def a = [ 1.0; 2.0 ] def b = $a$")
        self.assertEqual(config["b"], [1.0, 2.0])

    def test_constant_inside_array(self):
        """Константа внутри массива."""
        config = parse_text('def a = 1.5 def b = [ $a$; "x"; $a$ ]')
        self.assertEqual(config["b"], [1.5, "x", 1.5])

    def test_constant_in_nested_array(self):
        """Константа во вложенном массиве."""
        config = parse_text("def a = 1.5 def b = [ [ [ $a$ ] ] ]")
        self.assertEqual(config["b"], [[[1.5]]])

    def test_array_constant_inside_array(self):
        """Константа-массив внутри другого массива."""
        config = parse_text("def a = [ 1.0 ] def b = [ $a$; $a$ ]")
        self.assertEqual(config["b"], [[1.0], [1.0]])

    def test_chain_of_constants(self):
        """Цепочка констант: c зависит от b, b зависит от a."""
        text = "def a = 1.0 def b = [ $a$ ] def c = [ $b$; $a$ ]"
        self.assertEqual(parse_text(text)["c"], [[1.0], 1.0])

    def test_constant_keeps_its_value(self):
        """Сама константа тоже остаётся в результате."""
        config = parse_text("def a = 1.0 def b = $a$")
        self.assertEqual(list(config), ["a", "b"])

    def test_comment_inside_definition(self):
        """Комментарии внутри определения не мешают."""
        config = parse_text("def {- имя -} a = {- значение -} 1.0")
        self.assertEqual(config, {"a": 1.0})


class ErrorTests(unittest.TestCase):
    """Синтаксические ошибки и сообщения о них."""

    def test_redefinition(self):
        """Повторное определение константы."""
        message = error_text("def a = 1.0\ndef a = 2.0")
        self.assertIn("строка 2", message)
        self.assertIn("уже определена", message)

    def test_undefined_constant(self):
        """Использование неопределённой константы."""
        message = error_text("def a = $b$")
        self.assertIn("константа 'b' не определена", message)

    def test_use_before_definition(self):
        """Константу нельзя использовать до объявления."""
        message = error_text("def a = $b$\ndef b = 1.0")
        self.assertIn("не определена", message)

    def test_self_reference(self):
        """Константа не может ссылаться сама на себя."""
        message = error_text("def a = [ $a$ ]")
        self.assertIn("не определена", message)

    def test_undefined_inside_array(self):
        """Неопределённая константа внутри вложенного массива."""
        message = error_text("def a = [ [ $x$ ] ]")
        self.assertIn("'x'", message)

    def test_missing_def(self):
        """Определение должно начинаться с def."""
        message = error_text("a = 1.0")
        self.assertIn("ожидалось 'def'", message)

    def test_value_without_def(self):
        """Значение без определения."""
        message = error_text("1.5")
        self.assertIn("ожидалось 'def', получено число 1.5", message)

    def test_missing_name(self):
        """После def нет имени."""
        message = error_text("def = 1.0")
        self.assertIn("ожидалось имя", message)

    def test_def_as_name(self):
        """Слово def нельзя использовать как имя."""
        message = error_text("def def = 1.0")
        self.assertIn("ожидалось имя", message)

    def test_missing_equals(self):
        """После имени нет знака равенства."""
        message = error_text("def a 1.0")
        self.assertIn("ожидалось '='", message)

    def test_missing_value_at_end(self):
        """После знака равенства нет значения."""
        message = error_text("def a =")
        self.assertIn("ожидалось значение, получено конец файла", message)

    def test_missing_value_before_next_def(self):
        """Вместо значения идёт следующее определение."""
        message = error_text("def a =\ndef b = 1.0")
        self.assertIn("строка 2", message)
        self.assertIn("ожидалось значение", message)

    def test_trailing_semicolon(self):
        """Точка с запятой перед ] недопустима."""
        message = error_text("def a = [ 1.0; ]")
        self.assertIn("ожидалось значение, получено ']'", message)

    def test_leading_semicolon(self):
        """Точка с запятой в начале массива недопустима."""
        message = error_text("def a = [ ; 1.0 ]")
        self.assertIn("ожидалось значение", message)

    def test_missing_semicolon(self):
        """Между элементами массива нет точки с запятой."""
        message = error_text("def a = [ 1.0 2.0 ]")
        self.assertIn("ожидалось ']'", message)

    def test_unclosed_array(self):
        """Массив не закрыт."""
        message = error_text("def a = [ 1.0; 2.0")
        self.assertIn("ожидалось ']', получено конец файла", message)

    def test_unclosed_nested_array(self):
        """Вложенный массив не закрыт."""
        message = error_text("def a = [ [ 1.0 ]")
        self.assertIn("ожидалось ']'", message)

    def test_extra_bracket(self):
        """Лишняя закрывающая скобка."""
        message = error_text("def a = [ 1.0 ] ]")
        self.assertIn("ожидалось 'def', получено ']'", message)

    def test_number_too_large(self):
        """Слишком большое число."""
        message = error_text("def a = 1" + "0" * 400 + ".0")
        self.assertIn("число слишком велико", message)


if __name__ == "__main__":
    unittest.main()
