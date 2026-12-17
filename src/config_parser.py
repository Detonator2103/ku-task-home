"""Парсер: строит словарь констант из списка токенов."""

import math

from errors import ConfigError

KIND_NAMES = {
    "DEF": "'def'",
    "NAME": "имя",
    "EQUALS": "'='",
    "NUMBER": "число",
    "STRING": "строка",
    "CONST": "константа",
    "LBRACKET": "'['",
    "RBRACKET": "']'",
    "SEMICOLON": "';'",
    "EOF": "конец файла",
}
TEXT_KINDS = ("NAME", "NUMBER", "STRING", "CONST")


def describe(token):
    """Описывает токен для сообщения об ошибке."""
    name = KIND_NAMES[token.kind]
    if token.kind in TEXT_KINDS:
        return f"{name} {token.text}"
    return name


def parse_number(token):
    """Переводит токен NUMBER в число. Слишком большие числа — ошибка."""
    value = float(token.text)
    if math.isinf(value):
        raise ConfigError(token.line, "число слишком велико")
    return value


class Parser:
    """Разбирает токены: определения def, массивы и значения констант."""

    def __init__(self, tokens):
        """Запоминает токены; constants хранит уже вычисленные константы."""
        self.tokens = tokens
        self.pos = 0
        self.constants = {}

    def peek(self):
        """Возвращает текущий токен, не переходя к следующему."""
        return self.tokens[self.pos]

    def next_token(self):
        """Возвращает текущий токен и переходит к следующему (кроме EOF)."""
        token = self.tokens[self.pos]
        if token.kind != "EOF":
            self.pos += 1
        return token

    def expect(self, kind):
        """Читает токен и проверяет, что он нужного вида."""
        token = self.next_token()
        if token.kind != kind:
            raise ConfigError(
                token.line,
                f"ожидалось {KIND_NAMES[kind]}, получено {describe(token)}",
            )
        return token

    def evaluate_constant(self, token):
        """Вычисляет $имя$: возвращает значение ранее объявленной константы."""
        name = token.text[1:-1]
        if name not in self.constants:
            raise ConfigError(token.line, f"константа '{name}' не определена")
        return self.constants[name]

    def parse_array(self):
        """Читает массив [ значение; значение; ... ]. Скобка [ уже прочитана."""
        items = []
        if self.peek().kind == "RBRACKET":
            self.next_token()
            return items
        items.append(self.parse_value())
        while self.peek().kind == "SEMICOLON":
            self.next_token()
            items.append(self.parse_value())
        self.expect("RBRACKET")
        return items

    def parse_value(self):
        """Читает значение: число, строку, массив или $константу$."""
        token = self.next_token()
        if token.kind == "NUMBER":
            return parse_number(token)
        if token.kind == "STRING":
            return token.text[1:-1]
        if token.kind == "CONST":
            return self.evaluate_constant(token)
        if token.kind == "LBRACKET":
            return self.parse_array()
        raise ConfigError(
            token.line, f"ожидалось значение, получено {describe(token)}"
        )

    def parse_definition(self):
        """Читает одно определение: def имя = значение."""
        self.expect("DEF")
        name_token = self.expect("NAME")
        name = name_token.text
        if name in self.constants:
            raise ConfigError(
                name_token.line, f"константа '{name}' уже определена"
            )
        self.expect("EQUALS")
        self.constants[name] = self.parse_value()

    def parse(self):
        """Читает весь текст. Возвращает словарь: имя константы -> значение."""
        while self.peek().kind != "EOF":
            self.parse_definition()
        return self.constants


def parse(tokens):
    """Разбирает список токенов и возвращает словарь констант."""
    return Parser(tokens).parse()
