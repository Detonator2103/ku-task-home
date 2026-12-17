"""Запись результата в формате TOML."""

ESCAPES = {
    "\\": "\\\\",
    "\n": "\\n",
    "\t": "\\t",
    "\r": "\\r",
}
FIRST_PRINTABLE = 32
DELETE_CODE = 127


def escape_char(char):
    """Экранирует один символ для строки TOML."""
    if char in ESCAPES:
        return ESCAPES[char]
    if ord(char) < FIRST_PRINTABLE or ord(char) == DELETE_CODE:
        return f"\\u{ord(char):04x}"
    return char


def format_string(text):
    """Записывает строку в двойных кавычках с экранированием."""
    return '"' + "".join(escape_char(char) for char in text) + '"'


def format_value(value):
    """Записывает значение: строку, массив или число."""
    if isinstance(value, str):
        return format_string(value)
    if isinstance(value, list):
        items = ", ".join(format_value(item) for item in value)
        return f"[{items}]"
    return repr(value)


def to_toml(config):
    """Превращает словарь констант в текст TOML (по строке на константу)."""
    lines = []
    for name, value in config.items():
        lines.append(f"{name} = {format_value(value)}")
    if not lines:
        return ""
    return "\n".join(lines) + "\n"
