"""Перевод текста учебного конфигурационного языка в TOML."""

from config_parser import parse
from lexer import tokenize
from toml_writer import to_toml


def translate(text):
    """Переводит текст на учебном языке в текст TOML.

    Бросает ConfigError, если в тексте есть синтаксическая ошибка.
    """
    tokens = tokenize(text)
    config = parse(tokens)
    return to_toml(config)
