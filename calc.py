import sys
import os
import re
import json
from typing import Any, Callable

# Constants
NO_LIMIT = -1

# Associativity
OP_ASSO_LEFT = 0
OP_ASSO_RIGHT = 1

# Syntax
SYN_OPEN = {'(', '['}
SYN_CLOSE = {')', ']'}
SYN_MATCH = {')': '(', ']': '['}
SYN_SEPARATOR = ','

# Sandbox commands
CMD_QUIT = 'quit'
CMD_LOAD = 'load'
CMD_SAVE = 'save'
CMD_RESET = 'reset'
CMD_LIST = 'list'

# Token types
TOKT_VALUE = 0
TOKT_OP = 1
TOKT_FUNC = 2
TOKT_SYNTAX = 3

TOKT_STRS = [
    'value',
    'operator',
    'function',
    'syntax'
]

PATTERN_STR_NUMBER = r'\d+(?:\.\d+)?'
PATTERN_STR_IDENTIFIER = r'[a-zA-Z_]\w*'
PATTERN_STR_SYMBOL = r'[()\[\]+\-*/%^,]'

PATTERN_TOKEN = re.compile(
    fr'{PATTERN_STR_NUMBER}|{PATTERN_STR_IDENTIFIER}|{PATTERN_STR_SYMBOL}'
)


class Token:
    type: int
    text: str
    action: Callable[..., Any] | None
    value: Any

    def __init__(
        self,
        type: int,
        text: str,
        action: Callable[..., Any] = None,
        value: Any = None
    ):
        self.type = type
        self.text = text
        self.action = action
        self.value = value

    def __str__(self):
        value_str = '' if self.value is None else f', {self.value}'
        return f'Token({TOKT_STRS[self.type]}, "{self.text}"{value_str})'


# (min args, max args, function)
FUNCTIONS = {
    "min": (2, NO_LIMIT, min),
    "max": (2, NO_LIMIT, max)
}

FUNCTIONS_BUILTIN = set(FUNCTIONS.keys())

# (precedence, associativity, function)
OPERATORS = {
    "+":  (1, OP_ASSO_LEFT,  lambda x, y: x + y),
    "-":  (1, OP_ASSO_LEFT,  lambda x, y: x - y),
    "*":  (2, OP_ASSO_LEFT,  lambda x, y: x * y),
    "/":  (2, OP_ASSO_LEFT,  lambda x, y: x / y),
    "%":  (2, OP_ASSO_LEFT,  lambda x, y: x % y),
    "^":  (3, OP_ASSO_RIGHT, lambda x, y: x ** y),
    "u-": (4, OP_ASSO_RIGHT, lambda x: -x),
}


# Tokenize
def tokenize(expression, variables=None):
    if variables is None:
        variables = {}

    tokens = []
    position = 0

    for match in PATTERN_TOKEN.finditer(expression):

        # Ensure there are no invalid characters between tokens.
        if expression[position:match.start()].strip():
            raise ValueError(
                f"Invalid token: {expression[position:match.start()]}"
            )

        text = match.group()

        # Number
        if re.fullmatch(PATTERN_STR_NUMBER, text):
            value = float(text)

            if value.is_integer():
                value = int(value)

            token = Token(TOKT_VALUE, text, value=value)

        # Identifier (function)
        elif re.fullmatch(PATTERN_STR_IDENTIFIER, text):
            name = text.lower()
        
            if name in FUNCTIONS:
                token = Token(
                    TOKT_FUNC,
                    name,
                    action=FUNCTIONS[name][2]
                )
            elif name in variables:
                token = Token(
                    TOKT_VALUE,
                    name,
                    value=variables[name]
                )
            else:
                raise ValueError(f"Unknown identifier: '{name}'")
        
        # Syntax
        elif text in SYN_OPEN or text in SYN_CLOSE or text == SYN_SEPARATOR:
            token = Token(TOKT_SYNTAX, text)

        # Operator
        elif text in OPERATORS:
            action = OPERATORS[text][2]
            token = Token(TOKT_OP, text, action)

        else:
            raise ValueError(f"Unknown token: {text}")

        tokens.append(token)
        position = match.end()

    if expression[position:].strip():
        raise ValueError(f"Invalid token: {expression[position:]}")

    return tokens


# Shunting Yard
def shunting_yard(expression, variables=None):
    tokens = tokenize(expression, variables)

    output = []
    stack = []

    # Tracks each opening parenthesis and its function arguments.
    frames = []

    previous = None

    for i, token in enumerate(tokens):

        # Number
        if token.type == TOKT_VALUE:
            output.append(token)

        # Function
        elif token.type == TOKT_FUNC:

            if i + 1 >= len(tokens) or tokens[i + 1].text not in SYN_OPEN:
                raise ValueError(f"Expected '(' after function: {token.text}")

            stack.append(token)

        # Operator
        elif token.type == TOKT_OP:

            text = token.text

            # Detect unary negation
            if text == "-" and (
                previous is None
                or previous.type == TOKT_OP
                or previous.text in SYN_OPEN
                or previous.text == SYN_SEPARATOR
            ):
                text = "u-"
                token = Token(TOKT_OP, text, OPERATORS[text][2])

            precedence, associativity, _ = OPERATORS[text]

            while stack and stack[-1].type == TOKT_OP:
                top_precedence = OPERATORS[stack[-1].text][0]

                if (
                    top_precedence > precedence
                    or (
                        top_precedence == precedence
                        and associativity == OP_ASSO_LEFT
                    )
                ):
                    output.append(stack.pop())
                else:
                    break

            stack.append(token)

        # Opening parenthesis / bracket
        elif token.text in SYN_OPEN:

            function = (
                stack[-1]
                if stack and stack[-1].type == TOKT_FUNC
                else None
            )

            stack.append(token)

            frames.append({
                "open": token.text,
                "function": function,
                "commas": 0
            })

        # Function argument separator
        elif token.text == SYN_SEPARATOR:

            while stack and stack[-1].text not in SYN_OPEN:
                output.append(stack.pop())

            if not frames or frames[-1]["function"] is None:
                raise ValueError("Unexpected comma")

            if (
                previous is None
                or previous.text in SYN_OPEN
                or previous.text == SYN_SEPARATOR
            ):
                raise ValueError("Missing function argument")

            frames[-1]["commas"] += 1

        # Closing parenthesis / bracket
        elif token.text in SYN_CLOSE:

            if not frames:
                raise ValueError("Mismatched parentheses")

            frame = frames[-1]

            if SYN_MATCH[token.text] != frame["open"]:
                raise ValueError("Mismatched parentheses")

            if (
                previous is None
                or previous.text in SYN_OPEN
                or previous.text == SYN_SEPARATOR
            ):
                raise ValueError("Missing expression or function argument")

            while stack and stack[-1].text not in SYN_OPEN:
                output.append(stack.pop())

            if not stack:
                raise ValueError("Mismatched parentheses")

            stack.pop()

            frame = frames.pop()
            function = frame["function"]

            if function is not None:

                argc = frame["commas"] + 1

                min_args, max_args, _ = FUNCTIONS[function.text]

                if argc < min_args:
                    raise ValueError(
                        f"{function.text} expects at least {min_args} arguments"
                    )

                if max_args != NO_LIMIT and argc > max_args:
                    raise ValueError(
                        f"{function.text} expects at most {max_args} arguments"
                    )

                if not stack or stack[-1] is not function:
                    raise ValueError("Invalid function call")

                stack.pop()

                output.append(
                    Token(
                        TOKT_FUNC,
                        function.text,
                        function.action,
                        argc
                    )
                )

        else:
            raise ValueError(f"Unknown token: {token.text}")

        previous = token

    # Empty remaining operators onto output
    while stack:
        token = stack.pop()

        if token.type in (TOKT_FUNC, TOKT_SYNTAX):
            raise ValueError("Mismatched parentheses or function call")

        output.append(token)

    if frames:
        raise ValueError("Mismatched parentheses")

    return output


# Evaluate RPN
def evaluate(tokens):
    stack = []

    for token in tokens:

        # Value
        if token.type == TOKT_VALUE:
            stack.append(token)

        # Operator
        elif token.type == TOKT_OP:

            if token.text == "u-":
                if not stack:
                    raise ValueError("Missing operand")

                a = stack.pop().value
                result = token.action(a)

            else:
                if len(stack) < 2:
                    raise ValueError("Missing operands")

                b = stack.pop().value
                a = stack.pop().value

                result = token.action(a, b)

            stack.append(
                Token(TOKT_VALUE, str(result), value=result)
            )

        # Function
        elif token.type == TOKT_FUNC:

            argc = token.value

            if len(stack) < argc:
                raise ValueError(
                    f"Not enough arguments for function: {token.text}"
                )

            args = [item.value for item in stack[-argc:]]
            del stack[-argc:]

            result = token.action(*args)

            stack.append(
                Token(TOKT_VALUE, str(result), value=result)
            )

        else:
            raise ValueError(f"Invalid RPN token: {token.text}")

    if len(stack) != 1:
        raise ValueError(
            "Invalid expression: expected exactly one result"
        )

    return stack


def make_user_function(parameters, expression, variables):
    def function(*args):
        # Start with the current global variables
        local_variables = variables.copy()

        # Add the function's parameters
        local_variables.update(zip(parameters, args))

        # Evaluate the function expression
        rpn = shunting_yard(expression, local_variables)
        result = evaluate(rpn)[0].value

        return result

    return function
    

def save_definitions(filename, user_definitions):
    with open(filename, "w") as file:
        json.dump(user_definitions, file, indent=4)


def load_definitions(filename):
    try:
        with open(filename, "r") as file:
            return json.load(file)
    except FileNotFoundError:
        return {}


def sandbox(auto_path = None):
    user_definitions = {}
    variables = {}

    print("\nExpression Sandbox")
    print(f"Enter an expression to evaluate, or '{CMD_QUIT}' to exit.")
    print("-" * 40)
    
    
    def process_function(expression: str):
        global FUNCTIONS
        nonlocal user_definitions
        
        # Check for function definition
        function_definition = re.fullmatch(
            r'([a-zA-Z_]\w*)\s*\((.*?)\)\s*=\s*(.+)',
            expression
        )
        
        if not function_definition:
            return False

        name = function_definition.group(1).lower()
        parameters_text = function_definition.group(2)
        function_expression = function_definition.group(3)
        
        user_definitions[name] = expression
    
        # Parse parameters
        parameters = [
            p.strip().lower()
            for p in parameters_text.split(',')
            if p.strip()
        ]
    
        # Validate parameters
        if len(parameters) != len(parameters_text.split(',')) and parameters_text.strip():
            raise ValueError("Invalid function parameters")
    
        if len(parameters) != len(set(parameters)):
            raise ValueError("Duplicate function parameters")
    
        for parameter in parameters:
            if not re.fullmatch(PATTERN_STR_IDENTIFIER, parameter):
                raise ValueError(f"Invalid parameter: '{parameter}'")
    
        if name in FUNCTIONS:
            raise ValueError(f"Function '{name}' already exists")
    
        # Create and register the function
        action = make_user_function(
            parameters,
            function_expression,
            variables
        )
    
        FUNCTIONS[name] = (
            len(parameters),
            len(parameters),
            action
        )
    
        return True
        
    def process_variable(expression: str):
        nonlocal user_definitions, variables
        
        # Check for variable assignment
        assignment = re.fullmatch(
            r'([a-zA-Z_]\w*)\s*=\s*(.+)',
            expression
        )

        if not assignment:
            return False
            
        name = assignment.group(1).lower()
        
        user_definitions[name] = expression
        
        expression = assignment.group(2)

        rpn = shunting_yard(expression, variables)
        result = evaluate(rpn)[0].value

        variables[name] = result
        return True
        
    def process_user(expression: str):
        if process_function(expression):
            return True

        if process_variable(expression):
            return True
            
        return False
        
    def delete_var(name: str):
        global FUNCTIONS
        nonlocal user_definitions, variables
        
        del user_definitions[name]
        if var_name in variables:
            del variables[name]
        if var_name in FUNCTIONS:
            del FUNCTIONS[name]
            
    def list_vars(names: list[str]):
        nonlocal user_definitions
        for name in names:
            if name in user_definitions:
                print(user_definitions[name])
            else:
                print(name)
            
    def load_vars(path: str):
        nonlocal user_definitions
        loaded_definitions = load_definitions(path)
        # Add or replace each def
        for name, expr in loaded_definitions.items():
            if name in user_definitions:
                delete_var(name)
            process_user(expr)
        list_vars(loaded_definitions.keys())
        
    def save_vars(path: str):
        nonlocal user_definitions
        save_definitions(path, user_definitions)
        
    def process_command(expression: str):
        global FUNCTIONS
        nonlocal user_definitions, variables
        
        command_argv = expression.split(' ')
        command_argc = len(command_argv)

        if command_argc > 0:
            command = command_argv[0]
            if command == CMD_QUIT:
                if command_argc != 1:
                    print(f'Usage: {CMD_QUIT}')
                    return True
                print("\nExiting sandbox.")
                return None
            elif command == CMD_RESET:
                if command_argc < 1 or command_argc > 2:
                    print(f'Usage: {CMD_RESET} <variable?>')
                    return True
                # Reset one var if name given, otherwise reset all
                if command_argc == 2:
                    var_name = command_argv[1]
                    if var_name not in user_definitions:
                        raise KeyError(f'"{var_name}" is not a defined user variable')
                    delete_var(var_name)
                else:
                    # Delete all vars and user defs
                    user_definitions.clear()
                    variables.clear()
                    # Only clear non-builtin funcs
                    to_del = []
                    for func in FUNCTIONS:
                        if func not in FUNCTIONS_BUILTIN:
                            to_del.append(func)
                    for func in to_del:
                        del FUNCTIONS[func]
                return True
            elif command == CMD_LIST:
                if command_argc < 1 or command_argc > 2:
                    print(f'Usage: {CMD_LIST} <variable?>')
                    return True
                # List one var if name given, otherwise list all
                if command_argc == 2:
                    var_name = command_argv[1]
                    if var_name not in user_definitions:
                        raise KeyError(f'"{var_name}" is not a defined user variable')
                    list_vars([var_name])
                else:
                    list_vars(user_definitions.keys())
                return True
            elif command == CMD_LOAD:
                if command_argc != 2:
                    print(f'Usage: {CMD_LOAD} <file_path>')
                    return True
                path = command_argv[1]
                load_vars(path)
                return True
            elif command == CMD_SAVE:
                if command_argc != 2:
                    print(f'Usage: {CMD_SAVE} <file_path>')
                    return True
                path = command_argv[1]
                save_vars(path)
                return True
        return False
        
    if auto_path and os.path.exists(auto_path):
        load_vars(auto_path)
            
    while True:
        try:
            expression = input("\n> ").strip()
            if not expression:
                continue
                
            result = process_command(expression)
            if result is None:
                break
            if result == True:
                continue
                
            result = process_user(expression)
            if result == True:
                continue
            
            # Normal evaluation
            rpn = shunting_yard(expression, variables)
            result = evaluate(rpn)[0].value
            print(f"= {result}")

        except (ValueError, ZeroDivisionError, OverflowError) as e:
            print(f"Error: {e}")

        except KeyboardInterrupt:
            print("\n\nExiting sandbox.")
            break
    
    if auto_path:
        save_vars(auto_path)


if __name__ == "__main__":
    argc = len(sys.argv)
    auto_path = sys.argv[1] if argc >= 2 else None
    sandbox(auto_path)
