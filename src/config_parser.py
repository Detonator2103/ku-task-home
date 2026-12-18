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
CONST_NODE = "CONST_REF"


def describe(token):
    name = KIND_NAMES[token.kind]
    if token.kind in TEXT_KINDS:
        return f"{name} {token.text}"
    return name


def parse_number(token):
    value = float(token.text)
    if math.isinf(value):
        raise ConfigError(token.line, "число слишком велико")
    return value


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.constants = {}
        self.elements = []

    def peek(self):
        return self.tokens[self.pos]

    def next_token(self):
        token = self.tokens[self.pos]
        if token.kind != "EOF":
            self.pos += 1
        return token

    def expect(self, kind):
        token = self.next_token()
        if token.kind != kind:
            raise ConfigError(
                token.line,
                f"ожидалось {KIND_NAMES[kind]}, получено {describe(token)}",
            )
        return token

    def parse_array(self):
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
        token = self.next_token()
        if token.kind == "NUMBER":
            return parse_number(token)
        if token.kind == "STRING":
            return token.text[1:-1]
        if token.kind == "CONST":
            return (CONST_NODE, token.text[1:-1], token.line)
        if token.kind == "LBRACKET":
            return self.parse_array()
        raise ConfigError(
            token.line, f"ожидалось значение, получено {describe(token)}"
        )

    def parse_definition(self):
        self.expect("DEF")
        name_token = self.expect("NAME")
        name = name_token.text
        if name in self.constants:
            raise ConfigError(name_token.line, f"константа '{name}' уже определена")
        self.expect("EQUALS")
        # Сохраняем выражение, а не вычисляем его: ссылки могут быть
        # объявлены позднее, а циклы проверяются отдельно после разбора.
        self.constants[name] = self.parse_value()

    @staticmethod
    def references(node):
        """Возвращает ссылки на константы без рекурсивного обхода массивов."""
        found = []
        pending = [node]
        while pending:
            current = pending.pop()
            if isinstance(current, tuple) and current and current[0] == CONST_NODE:
                found.append((current[1], current[2]))
            elif isinstance(current, list):
                pending.extend(reversed(current))
        return found

    def constant_order(self):
        """Итеративная топологическая сортировка графа зависимостей."""
        dependencies = {
            name: self.references(expression)
            for name, expression in self.constants.items()
        }
        state = {}  # 0/отсутствует — не посещена, 1 — активна, 2 — готова
        order = []

        for root in self.constants:
            if state.get(root, 0) == 2:
                continue
            state[root] = 1
            stack = [(root, 0)]

            while stack:
                name, index = stack[-1]
                refs = dependencies[name]
                if index >= len(refs):
                    state[name] = 2
                    order.append(name)
                    stack.pop()
                    continue

                dependency, line = refs[index]
                stack[-1] = (name, index + 1)
                if dependency not in self.constants:
                    raise ConfigError(line, f"константа '{dependency}' не определена")

                dependency_state = state.get(dependency, 0)
                if dependency_state == 1:
                    raise ConfigError(
                        line,
                        f"обнаружена циклическая зависимость констант: '{dependency}'",
                    )
                if dependency_state == 0:
                    state[dependency] = 1
                    stack.append((dependency, 0))

        return order

    @staticmethod
    def evaluate(expression, resolved):
        """Вычисляет AST итеративно, не используя рекурсивные вызовы."""
        tasks = [("visit", expression)]
        values = []

        while tasks:
            action, node = tasks.pop()
            if action == "build_list":
                count = node
                if count:
                    items = values[-count:]
                    del values[-count:]
                else:
                    items = []
                values.append(items)
                continue

            if isinstance(node, tuple) and node and node[0] == CONST_NODE:
                name, line = node[1], node[2]
                if name not in resolved:
                    raise ConfigError(line, f"константа '{name}' не определена")
                values.append(resolved[name])
            elif isinstance(node, list):
                tasks.append(("build_list", len(node)))
                for item in reversed(node):
                    tasks.append(("visit", item))
            else:
                values.append(node)

        return values[0]

    def resolve(self):
        resolved = {}
        for name in self.constant_order():
            resolved[name] = self.evaluate(self.constants[name], resolved)
        return [self.evaluate(element, resolved) for element in self.elements]

    def parse(self):
        while self.peek().kind != "EOF":
            if self.peek().kind == "DEF":
                self.parse_definition()
            else:
                self.elements.append(self.parse_value())
        return self.resolve()


def parse(tokens):
    return Parser(tokens).parse()
