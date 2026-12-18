ESCAPES = {
    "\\": "\\\\",
    "\n": "\\n",
    "\t": "\\t",
    "\r": "\\r",
}
FIRST_PRINTABLE = 32
DELETE_CODE = 127


def escape_char(char):
    if char in ESCAPES:
        return ESCAPES[char]
    if ord(char) < FIRST_PRINTABLE or ord(char) == DELETE_CODE:
        return f"\\u{ord(char):04x}"
    return char


def format_string(text):
    return '"' + "".join(escape_char(char) for char in text) + '"'


def format_value(value):
    if isinstance(value, str):
        return format_string(value)
    if isinstance(value, list):
        items = ", ".join(format_value(item) for item in value)
        return f"[{items}]"
    return repr(value)


def to_toml(elements):
    lines = [f"i{index} = {format_value(value)}"
             for index, value in enumerate(elements, start=1)]
    if not lines:
        return ""
    return "\n".join(lines) + "\n"
