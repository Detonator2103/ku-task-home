from config_parser import parse
from lexer import tokenize
from toml_writer import to_toml


def translate(text):
    tokens = tokenize(text)
    config = parse(tokens)
    return to_toml(config)
