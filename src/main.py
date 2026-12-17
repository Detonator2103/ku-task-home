"""Командная строка: перевод учебного конфигурационного языка в TOML."""

import argparse
import sys

from errors import ConfigError
from translator import translate

EXIT_ERROR = 1
FILE_ENCODING = "utf-8-sig"


def parse_arguments():
    """Разбирает параметры командной строки."""
    parser = argparse.ArgumentParser(
        description="Переводит учебный конфигурационный язык в TOML"
    )
    parser.add_argument(
        "-i", "--input", required=True,
        help="путь к файлу с конфигурацией",
    )
    return parser.parse_args()


def translate_file(path):
    """Читает файл и возвращает результат перевода в виде текста TOML."""
    with open(path, encoding=FILE_ENCODING) as file:
        return translate(file.read())


def fail(message):
    """Печатает сообщение об ошибке в stderr и завершает работу."""
    print(f"Ошибка: {message}", file=sys.stderr)
    sys.exit(EXIT_ERROR)


def main():
    """Запускает транслятор: результат печатается в стандартный вывод."""
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    options = parse_arguments()
    try:
        result = translate_file(options.input)
    except OSError:
        fail(f"не удалось прочитать файл: {options.input}")
    except UnicodeDecodeError:
        fail("файл должен быть в кодировке UTF-8")
    except ConfigError as error:
        fail(str(error))
    sys.stdout.write(result)


if __name__ == "__main__":
    main()
