class ConfigError(Exception):
    def __init__(self, line, message):
        super().__init__(f"строка {line}: {message}")
        self.line = line
        self.message = message
