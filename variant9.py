import sys
import yaml
import re

class ConfigParser:
    def __init__(self):
        self.constants = {}
        self.data = {}

    def remove_comments(self, text):
        # Удаляем однострочные комментарии
        lines = text.split('\n')
        cleaned_lines = []
        for line in lines:
            if '*>' in line:
                line = line.split('*>')[0]
            cleaned_lines.append(line)
        text = '\n'.join(cleaned_lines)
        
        # Удаляем многострочные комментарии
        text = re.sub(r'\|#.*?#\|', '', text, flags=re.DOTALL)
        return text

    def parse_number(self, token):
        # Упрощённый парсинг чисел (десятичные)
        try:
            return int(token)
        except ValueError:
            try:
                return float(token)
            except ValueError:
                return token

    def parse_array(self, tokens, index):
        arr = []
        while index < len(tokens) and tokens[index] != ']':
            if tokens[index] == '[':
                sub_arr, index = self.parse_array(tokens, index + 1)
                arr.append(sub_arr)
            elif tokens[index] == ',':
                index += 1
                continue
            else:
                # Проверяем, не является ли токен константой
                if tokens[index] in self.constants:
                    arr.append(self.constants[tokens[index]])
                else:
                    arr.append(self.parse_number(tokens[index]))
                index += 1
        return arr, index + 1

    def parse_assignment(self, tokens, index):
        # значение -> имя
        if len(tokens) < 3 or tokens[1] != '->':
            raise SyntaxError("Ожидается '->' в объявлении константы")
        value = self.parse_number(tokens[0])
        name = tokens[2]
        self.constants[name] = value
        return index + 3

    def parse_constant_expr(self, tokens, index):
        # @{имя 1 +}
        if tokens[index] != '@{':
            raise SyntaxError("Ожидается '@{' для вычисления константы")
        stack = []
        index += 1
        while index < len(tokens) and tokens[index] != '}':
            token = tokens[index]
            if token in self.constants:
                stack.append(self.constants[token])
            elif token.isdigit() or (token[0] == '-' and token[1:].isdigit()):
                stack.append(int(token))
            elif token in ['+', '-', '*', '/']:
                if len(stack) < 2:
                    raise SyntaxError(f"Недостаточно операндов для операции {token}")
                b = stack.pop()
                a = stack.pop()
                if token == '+':
                    stack.append(a + b)
                elif token == '-':
                    stack.append(a - b)
                elif token == '*':
                    stack.append(a * b)
                elif token == '/':
                    stack.append(a / b)
            elif token == 'sort()':
                if not stack:
                    raise SyntaxError("Недостаточно операндов для sort()")
                arr = stack.pop()
                if isinstance(arr, list):
                    stack.append(sorted(arr))
                else:
                    raise TypeError("sort() применяется только к массивам")
            index += 1
        return stack[0], index + 1

    def tokenize(self, text):
        # Простейшая токенизация
        tokens = []
        buffer = ""
        i = 0
        while i < len(text):
            ch = text[i]
            if ch.isspace():
                if buffer:
                    tokens.append(buffer)
                    buffer = ""
            elif ch in '[],{}@':
                if buffer:
                    tokens.append(buffer)
                    buffer = ""
                tokens.append(ch)
            elif ch == '-' and i + 1 < len(text) and text[i + 1] == '>':
                if buffer:
                    tokens.append(buffer)
                    buffer = ""
                tokens.append('->')
                i += 1
            else:
                buffer += ch
            i += 1
        if buffer:
            tokens.append(buffer)
        return tokens

    def parse(self, text):
        text = self.remove_comments(text)
        tokens = self.tokenize(text)
        i = 0
        while i < len(tokens):
            if tokens[i] == '[':
                arr, i = self.parse_array(tokens, i + 1)
                self.data = arr  # В данном варианте только массивы
            elif re.match(r'[_a-zA-Z]+', tokens[i]) and i + 1 < len(tokens) and tokens[i + 1] == '->':
                i = self.parse_assignment(tokens[i:], 0) + i
            elif tokens[i] == '@{':
                val, i = self.parse_constant_expr(tokens, i)
                self.data = {'computed': val}
            else:
                i += 1
        return self.data

def main():
    input_text = sys.stdin.read()
    parser = ConfigParser()
    try:
        result = parser.parse(input_text)
        yaml_output = yaml.dump(result, default_flow_style=False, allow_unicode=True)
        sys.stdout.write(yaml_output)
    except Exception as e:
        sys.stderr.write(f"Ошибка: {e}\n")
        sys.exit(1)

if __name__ == "__main__":
    main()