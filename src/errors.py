"""Исключения транслятора."""


class ConfigError(Exception):
    """Ошибка в тексте конфигурации (с номером строки)."""

    def __init__(self, line, message):
        """Запоминает номер строки и текст ошибки."""
        super().__init__(f"строка {line}: {message}")
        self.line = line
        self.message = message
