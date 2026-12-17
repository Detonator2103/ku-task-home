import re
from collections import namedtuple

from errors import ConfigError

Token = namedtuple("Token", ["kind", "text", "line"])

TOKEN_PATTERN = re.compile(
    r"""
    (?P<SKIP>\s+)
    |(?P<COMMENT>\{-.*?-\})
    |(?P<NUMBER>[+-]?[0-9]+\.[0-9]+)
    |(?P<STRING>"[^"]*")
    |(?P<CONST>\$[a-z]+\$)
    |(?P<WORD>[a-z]+)
    |(?P<SYMBOL>[=\[\];])
    """,
    re.VERBOSE | re.DOTALL,
)

SKIPPED_KINDS = ("SKIP", "COMMENT")
KEYWORD_DEF = "def"
SYMBOL_KINDS = {
    "=": "EQUALS",
    "[": "LBRACKET",
    "]": "RBRACKET",
    ";": "SEMICOLON",
}


def explain_error(text, pos):
    char = text[pos]
    if text.startswith("{-", pos):
        return "не закрыт комментарий"
    if char == '"':
        return "не закрыта строка"
    if char == "$":
        return "неверная константа (ожидается вид $имя$)"
    if char.isdigit() or (char in "+-" and text[pos + 1:pos + 2].isdigit()):
        return "неверное число (ожидается вид 1.5)"
    return f"неожиданный символ '{char}'"


def make_token(kind, text, line):
    if kind == "WORD":
        return Token("DEF" if text == KEYWORD_DEF else "NAME", text, line)
    if kind == "SYMBOL":
        return Token(SYMBOL_KINDS[text], text, line)
    return Token(kind, text, line)


def tokenize(text):
    tokens = []
    pos = 0
    line = 1
    while pos < len(text):
        match = TOKEN_PATTERN.match(text, pos)
        if match is None:
            raise ConfigError(line, explain_error(text, pos))
        kind = match.lastgroup
        if kind not in SKIPPED_KINDS:
            tokens.append(make_token(kind, match.group(), line))
        line += match.group().count("\n")
        pos = match.end()
    tokens.append(Token("EOF", "", line))
    return tokens
