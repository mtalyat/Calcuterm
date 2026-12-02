import sys
import os
import re
import json
import math
import random
import statistics
import subprocess
from typing import Any, Callable

# Terminal presentation
RESET = '\033[0m'
BOLD = '\033[1m'
CYAN = '\033[96m'
BLUE = '\033[94m'
GREEN = '\033[92m'
YELLOW = '\033[93m'
MAGENTA = '\033[95m'
RED = '\033[91m'
GRAY = '\033[90m'

USE_COLOR = sys.stdout.isatty() and 'NO_COLOR' not in os.environ

def color(code: str, text: str) -> str:
    return f'{code}{text}{RESET}' if USE_COLOR else text

# Constants
NO_LIMIT = -1

# OS-specific
OS_CLEAR = 'cls' if os.name == 'nt' else 'clear'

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
CMD_CLEAR = 'clear'
CMD_MODE = 'mode'
CMDS_FORMAT = {
    'hex': lambda x: f'0x{x:X}',
    'bin': lambda x: f'0b{x:b}'
}

# Mode
MODE_DEG = 0
MODE_RAD = 1
MODES = {
    'deg': MODE_DEG,
    'rad': MODE_RAD,
}
CURRENT_MODE = MODE_DEG
CURRENT_MODE_MULTIPLIER = 1.0 # default is rads (1.0)

def set_mode(mode: int):
    global CURRENT_MODE, CURRENT_MODE_MULTIPLIER
    CURRENT_MODE = mode
    if mode == MODE_DEG:
        CURRENT_MODE_MULTIPLIER = math.pi / 180.0 # deg to rad
    else:
        # default is radians
        CURRENT_MODE_MULTIPLIER = 1.0 # rad to rad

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


class UserResult:
    value: Any
    success: bool

    def __init__(self, value: Any = 0.0, success: bool = False):
        self.value = value
        self.success = success

    def __bool__(self):
        return self.success


def _normalize_variadic_args(*args):
    if len(args) == 1 and isinstance(args[0], (list, tuple)):
        return tuple(args[0])
    return args


def _build_array(*items):
    return list(items)


def _is_vector(value):
    return isinstance(value, list) and all(not isinstance(item, list) for item in value)


def _is_matrix(value):
    if not isinstance(value, list) or not value:
        return False
    if not all(isinstance(row, list) for row in value):
        return False
    row_length = len(value[0])
    return all(len(row) == row_length for row in value)


def _apply_unary_elementwise(value, operation):
    if isinstance(value, list):
        return [_apply_unary_elementwise(item, operation) for item in value]
    return operation(value)


def _apply_binary_elementwise(left, right, operation):
    if isinstance(left, list) and isinstance(right, list):
        if len(left) != len(right):
            raise ValueError("Array size mismatch")
        return [
            _apply_binary_elementwise(l, r, operation)
            for l, r in zip(left, right)
        ]
    if isinstance(left, list):
        return [_apply_binary_elementwise(item, right, operation) for item in left]
    if isinstance(right, list):
        return [_apply_binary_elementwise(left, item, operation) for item in right]
    return operation(left, right)


def _dot_product(left, right):
    if len(left) != len(right):
        raise ValueError("Vector size mismatch")
    return sum(l * r for l, r in zip(left, right))


def _matrix_multiply(left, right):
    if _is_vector(left) and _is_vector(right):
        return _dot_product(left, right)

    if _is_matrix(left) and _is_vector(right):
        if len(left[0]) != len(right):
            raise ValueError("Matrix/vector dimension mismatch")
        return [_dot_product(row, right) for row in left]

    if _is_vector(left) and _is_matrix(right):
        if len(left) != len(right):
            raise ValueError("Vector/matrix dimension mismatch")
        columns = list(zip(*right))
        return [_dot_product(left, list(column)) for column in columns]

    if _is_matrix(left) and _is_matrix(right):
        if len(left[0]) != len(right):
            raise ValueError("Matrix dimension mismatch")
        columns = list(zip(*right))
        return [
            [_dot_product(row, list(column)) for column in columns]
            for row in left
        ]

    raise ValueError("Matrix multiplication requires vectors or 2D matrices")


def _require_non_negative_int(value, name):
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a non-negative integer")
    if isinstance(value, float):
        if not value.is_integer():
            raise ValueError(f"{name} must be a non-negative integer")
        value = int(value)
    if not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")
    return value


def _random_value(*args):
    if len(args) == 0:
        return random.random()
    if len(args) == 1:
        return random.uniform(0, args[0])
    return random.uniform(args[0], args[1])


def _random_seed(seed_value):
    random.seed(seed_value)
    return seed_value


def _random_vector(length, *args):
    length = _require_non_negative_int(length, "Vector length")
    return [_random_value(*args) for _ in range(length)]


def _random_matrix(rows, cols, *args):
    rows = _require_non_negative_int(rows, "Matrix rows")
    cols = _require_non_negative_int(cols, "Matrix columns")
    return [
        [_random_value(*args) for _ in range(cols)]
        for _ in range(rows)
    ]


# (min args, max args, function)
FUNCTIONS_BUILTIN = {
    # -------------------------
    # Basic
    # -------------------------
    "abs":       (1, 1, abs),
    "min":       (1, NO_LIMIT, lambda *x: min(_normalize_variadic_args(*x))),
    "max":       (1, NO_LIMIT, lambda *x: max(_normalize_variadic_args(*x))),
    "sum":       (1, NO_LIMIT, lambda *x: sum(_normalize_variadic_args(*x))),
    "round":     (1, 2, round),
    "pow":       (2, 3, pow),
    "divmod":    (2, 2, divmod),
    "clamp":     (3, 3, lambda x, a, b: max(a, min(x, b))),
    "sign":      (1, 1, lambda x: (x > 0) - (x < 0)),

    # -------------------------
    # Powers and roots
    # -------------------------
    "pow":       (1, 2, math.pow),
    "sqrt":      (1, 1, math.sqrt),
    "isqrt":     (1, 1, math.isqrt),
    "exp":       (1, 1, math.exp),
    "exp2":      (1, 1, lambda x: 2 ** x),
    "expm1":     (1, 1, math.expm1),

    # -------------------------
    # Logarithms
    # -------------------------
    "log":       (1, 2, math.log),
    "log2":      (1, 1, math.log2),
    "log10":     (1, 1, math.log10),
    "log1p":     (1, 1, math.log1p),

    # -------------------------
    # Trigonometry
    # -------------------------
    "sin":       (1, 1, lambda x: math.sin(x * CURRENT_MODE_MULTIPLIER)),
    "cos":       (1, 1, lambda x: math.cos(x * CURRENT_MODE_MULTIPLIER)),
    "tan":       (1, 1, lambda x: math.tan(x * CURRENT_MODE_MULTIPLIER)),

    "asin":      (1, 1, lambda x: math.asin(x) / CURRENT_MODE_MULTIPLIER),
    "acos":      (1, 1, lambda x: math.acos(x) / CURRENT_MODE_MULTIPLIER),
    "atan":      (1, 1, lambda x: math.atan(x) / CURRENT_MODE_MULTIPLIER),
    "atan2":     (2, 2, lambda y, x: math.atan2(y, x) / CURRENT_MODE_MULTIPLIER),

    # -------------------------
    # Hyperbolic
    # -------------------------
    "sinh":      (1, 1, lambda x: math.sinh(x * CURRENT_MODE_MULTIPLIER)),
    "cosh":      (1, 1, lambda x: math.cosh(x * CURRENT_MODE_MULTIPLIER)),
    "tanh":      (1, 1, lambda x: math.tanh(x * CURRENT_MODE_MULTIPLIER)),

    "asinh":     (1, 1, lambda x: math.asinh(x) / CURRENT_MODE_MULTIPLIER),
    "acosh":     (1, 1, lambda x: math.acosh(x) / CURRENT_MODE_MULTIPLIER),
    "atanh":     (1, 1, lambda x: math.atanh(x) / CURRENT_MODE_MULTIPLIER),

    # -------------------------
    # Angle conversion
    # -------------------------
    "degrees":   (1, 1, math.degrees),
    "radians":   (1, 1, math.radians),

    # -------------------------
    # Rounding and fractions
    # -------------------------
    "ceil":      (1, 1, math.ceil),
    "floor":     (1, 1, math.floor),
    "trunc":     (1, 1, math.trunc),
    "modf":      (1, 1, math.modf),
    "frexp":     (1, 1, math.frexp),
    "ldexp":     (2, 2, math.ldexp),

    # -------------------------
    # Arithmetic helpers
    # -------------------------
    "fmod":      (2, 2, math.fmod),
    "remainder": (2, 2, math.remainder),
    "copysign":  (2, 2, math.copysign),
    "hypot":     (1, NO_LIMIT, math.hypot),
    "nextafter": (2, 2, math.nextafter),
    "ulp":       (1, 1, math.ulp),

    # -------------------------
    # Factorials and combinatorics
    # -------------------------
    "factorial": (1, 1, math.factorial),
    "comb":      (2, 2, math.comb),
    "perm":      (2, 2, math.perm),
    "gcd":       (2, NO_LIMIT, math.gcd),
    "lcm":       (2, NO_LIMIT, math.lcm),

    # -------------------------
    # Floating-point utilities
    # -------------------------
    "isfinite":  (1, 1, math.isfinite),
    "isinf":     (1, 1, math.isinf),
    "isnan":     (1, 1, math.isnan),
    "isclose":   (2, 4, math.isclose),
    "fsum":      (1, NO_LIMIT, lambda *x: math.fsum(_normalize_variadic_args(*x))),
    "prod":      (1, NO_LIMIT, lambda *x: math.prod(_normalize_variadic_args(*x))),

    # -------------------------
    # Statistics
    # -------------------------
    "mean":      (1, NO_LIMIT, lambda *x: statistics.mean(_normalize_variadic_args(*x))),
    "fmean":     (1, NO_LIMIT, lambda *x: statistics.fmean(_normalize_variadic_args(*x))),
    "median":    (1, NO_LIMIT, lambda *x: statistics.median(_normalize_variadic_args(*x))),
    "median_low":  (1, NO_LIMIT, lambda *x: statistics.median_low(_normalize_variadic_args(*x))),
    "median_high": (1, NO_LIMIT, lambda *x: statistics.median_high(_normalize_variadic_args(*x))),
    "mode":      (1, NO_LIMIT, lambda *x: statistics.mode(_normalize_variadic_args(*x))),
    "variance":  (2, NO_LIMIT, lambda *x: statistics.variance(_normalize_variadic_args(*x))),
    "pvariance": (1, NO_LIMIT, lambda *x: statistics.pvariance(_normalize_variadic_args(*x))),
    "stdev":     (2, NO_LIMIT, lambda *x: statistics.stdev(_normalize_variadic_args(*x))),
    "pstdev":    (1, NO_LIMIT, lambda *x: statistics.pstdev(_normalize_variadic_args(*x))),
    "geomean":   (1, NO_LIMIT, lambda *x: statistics.geometric_mean(_normalize_variadic_args(*x))),
    "harmonic":  (1, NO_LIMIT, lambda *x: statistics.harmonic_mean(_normalize_variadic_args(*x))),

    # -------------------------
    # Special functions
    # -------------------------
    "gamma":     (1, 1, math.gamma),
    "lgamma":    (1, 1, math.lgamma),
    "erf":       (1, 1, math.erf),
    "erfc":      (1, 1, math.erfc),

    # -------------------------
    # Interpolation
    # -------------------------
    "lerp":      (3, 3, lambda a, b, t: a + (b - a) * t),

    # -------------------------
    # Random
    # -------------------------
    "seed":      (1, 1, _random_seed),
    "rand":      (0, 2, _random_value),
    "randint":   (2, 2, random.randint),
    "randvec":   (1, 3, _random_vector),
    "randmat":   (2, 4, _random_matrix),
}

# Built-in variables
VARIABLES_BUILTIN = {
    # -------------------------
    # Mathematical constants
    # -------------------------
    "pi":       math.pi,
    "e":        math.e,
    "tau":      math.tau,
    "phi":      (1 + math.sqrt(5)) / 2,

    # -------------------------
    # Infinity and special values
    # -------------------------
    "inf":      math.inf,
    "nan":      math.nan,

    # -------------------------
    # Angle conversions
    # -------------------------
    "d2r": math.pi / 180,
    "r2d": 180 / math.pi,
}

def reset_builtin():
    global FUNCTIONS, FUNCTIONS_BUILTIN, VARIABLES, VARIABLES_BUILTIN
    FUNCTIONS = FUNCTIONS_BUILTIN.copy()
    VARIABLES = VARIABLES_BUILTIN.copy()
reset_builtin()

# (precedence, associativity, function)
# (precedence, associativity, function)
OPERATORS = {
    # -------------------------
    # Logical
    # -------------------------
    "or":       (1, OP_ASSO_LEFT,  lambda x, y: x or y),
    "and":      (2, OP_ASSO_LEFT,  lambda x, y: x and y),
    "not":      (3, OP_ASSO_RIGHT, lambda x: not x),

    # -------------------------
    # Comparisons
    # -------------------------
    "==":       (4, OP_ASSO_LEFT,  lambda x, y: x == y),
    "!=":       (4, OP_ASSO_LEFT,  lambda x, y: x != y),
    "<":        (4, OP_ASSO_LEFT,  lambda x, y: x < y),
    "<=":       (4, OP_ASSO_LEFT,  lambda x, y: x <= y),
    ">":        (4, OP_ASSO_LEFT,  lambda x, y: x > y),
    ">=":       (4, OP_ASSO_LEFT,  lambda x, y: x >= y),

    # -------------------------
    # Bitwise
    # -------------------------
    "|":        (5, OP_ASSO_LEFT,  lambda x, y: x | y),
    "^":        (6, OP_ASSO_LEFT,  lambda x, y: x ^ y),
    "&":        (7, OP_ASSO_LEFT,  lambda x, y: x & y),
    "<<":       (8, OP_ASSO_LEFT,  lambda x, y: x << y),
    ">>":       (8, OP_ASSO_LEFT,  lambda x, y: x >> y),

    # -------------------------
    # Arithmetic
    # -------------------------
    "+":        (9, OP_ASSO_LEFT,  lambda x, y: _apply_binary_elementwise(x, y, lambda a, b: a + b)),
    "-":        (9, OP_ASSO_LEFT,  lambda x, y: _apply_binary_elementwise(x, y, lambda a, b: a - b)),

    "*":        (10, OP_ASSO_LEFT, lambda x, y: _apply_binary_elementwise(x, y, lambda a, b: a * b)),
    "@":        (10, OP_ASSO_LEFT, _matrix_multiply),
    "/":        (10, OP_ASSO_LEFT, lambda x, y: _apply_binary_elementwise(x, y, lambda a, b: a / b)),
    "//":       (10, OP_ASSO_LEFT, lambda x, y: _apply_binary_elementwise(x, y, lambda a, b: a // b)),
    "%":        (10, OP_ASSO_LEFT, lambda x, y: _apply_binary_elementwise(x, y, lambda a, b: a % b)),

    # -------------------------
    # Unary
    # -------------------------
    "u+":       (11, OP_ASSO_RIGHT, lambda x: _apply_unary_elementwise(x, lambda value: +value)),
    "u-":       (11, OP_ASSO_RIGHT, lambda x: _apply_unary_elementwise(x, lambda value: -value)),
    "~":        (11, OP_ASSO_RIGHT, lambda x: _apply_unary_elementwise(x, lambda value: ~value)),

    # -------------------------
    # Exponentiation
    # -------------------------
    "**":       (12, OP_ASSO_RIGHT, lambda x, y: _apply_binary_elementwise(x, y, lambda a, b: a ** b)),
}


PATTERN_STR_HEX = '0x'
PATTERN_STR_BIN = '0b'
PATTERN_STR_NUMBER = fr'(?:{PATTERN_STR_HEX}[a-fA-F0-9]+|{PATTERN_STR_BIN}[01]+|\d+(?:\.\d+)?)'
PATTERN_STR_IDENTIFIER = r'[a-zA-Z_]\w*'
PATTERN_STR_SYMBOL = f'(?:{"|".join(re.escape(op) for op in sorted(OPERATORS, key=len, reverse=True))})'
PATTERN_STR_SYNTAX = r'[()\[\],]'

PATTERN_TOKEN = re.compile(
    fr'{PATTERN_STR_NUMBER}|{PATTERN_STR_IDENTIFIER}|{PATTERN_STR_SYMBOL}|{PATTERN_STR_SYNTAX}'
)


# Tokenize
def tokenize(expression, variables = None):
    global VARIABLES
    if variables is None:
        variables = VARIABLES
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
            if text.startswith(PATTERN_STR_BIN):
                value = int(text, 2)
            elif text.startswith(PATTERN_STR_HEX):
                value = int(text, 16)
            else:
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
def shunting_yard(expression, variables = None):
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

            if i + 1 >= len(tokens) or tokens[i + 1].text != "(":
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
                "is_array": token.text == "[" and function is None,
                "commas": 0
            })

        # Function argument separator
        elif token.text == SYN_SEPARATOR:

            while stack and stack[-1].text not in SYN_OPEN:
                output.append(stack.pop())

            if (
                not frames
                or (
                    frames[-1]["function"] is None
                    and not frames[-1]["is_array"]
                )
            ):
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

            is_empty_array = (
                frame["is_array"]
                and previous is not None
                and previous.text == frame["open"]
            )
            is_empty_function_call = (
                frame["function"] is not None
                and previous is not None
                and previous.text == frame["open"]
                and FUNCTIONS[frame["function"].text][0] == 0
            )
            if (
                previous is None
                or previous.text == SYN_SEPARATOR
                or (
                    previous.text in SYN_OPEN
                    and not is_empty_array
                    and not is_empty_function_call
                )
            ):
                raise ValueError("Missing expression or function argument")

            while stack and stack[-1].text not in SYN_OPEN:
                output.append(stack.pop())

            if not stack:
                raise ValueError("Mismatched parentheses")

            stack.pop()

            frame = frames.pop()
            function = frame["function"]
            is_array = frame["is_array"]

            if is_array:
                argc = (
                    0
                    if previous is not None and previous.text == frame["open"]
                    else frame["commas"] + 1
                )

                output.append(
                    Token(
                        TOKT_FUNC,
                        "array",
                        _build_array,
                        argc
                    )
                )

                continue

            if function is not None:

                argc = (
                    0
                    if previous is not None and previous.text == frame["open"]
                    else frame["commas"] + 1
                )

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
    

def calculate(text: str):
    rpn = shunting_yard(text)
    results = evaluate(rpn)
    return [r.value for r in results]


def make_user_function(parameters, expression):
    def function(*args):
        global VARIABLES
        # Start with the current global variables
        local_variables = VARIABLES.copy()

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
    except Exception:
        return {}


def sandbox(auto_path = None):
    user_definitions = {}

    if os.name == 'nt':
        os.system('')

    def print_header():
        print()
        print(color(CYAN + BOLD, '  CALCUTERM'))
        print(color(GRAY, '  Expression workspace'))
        print()
        print(color(GRAY, '  ' + 'help' + ' for commands  |  ' + CMD_QUIT + ' to exit'))
        print(color(GRAY, '  ' + '-' * 58))

    print_header()

    def print_output(value):
        print(color(GRAY, '< ') + color(YELLOW, str(value)))
    
    def process_function(expression: str) -> UserResult:
        global FUNCTIONS
        nonlocal user_definitions
        
        # Check for function definition
        function_definition = re.fullmatch(
            r'([a-zA-Z_]\w*)\s*\((.*?)\)\s*=\s*(.+)',
            expression
        )
        
        if not function_definition:
            return UserResult()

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
            function_expression
        )
    
        FUNCTIONS[name] = (
            len(parameters),
            len(parameters),
            action
        )
    
        return UserResult(value=expression, success=True)
        
    def process_variable(expression: str) -> UserResult:
        global VARIABLES
        nonlocal user_definitions
        
        # Check for variable assignment
        assignment = re.fullmatch(
            r'([a-zA-Z_]\w*)\s*=\s*(.+)',
            expression
        )

        if not assignment:
            return UserResult()
            
        name = assignment.group(1).lower()
        
        user_definitions[name] = expression
        
        expression = assignment.group(2)

        rpn = shunting_yard(expression)
        result = evaluate(rpn)[0].value

        VARIABLES[name] = result
        return UserResult(value=result, success=True)
        
    def process_user(expression: str) -> UserResult:
        result = process_function(expression)
        if result.success:
            return result

        result = process_variable(expression)
        if result.success:
            return result
            
        return UserResult()
        
    def delete_var(name: str):
        global FUNCTIONS, VARIABLES
        nonlocal user_definitions
        
        del user_definitions[name]
        if name in VARIABLES:
            del VARIABLES[name]
        if name in FUNCTIONS:
            del FUNCTIONS[name]
            
    def list_vars(names: list[str]):
        nonlocal user_definitions
        for name in names:
            if name in user_definitions:
                print(f'  {color(YELLOW, user_definitions[name])}')
            else:
                print(f'  {color(MAGENTA, name)}')
            
    def load_vars(path: str):
        nonlocal user_definitions
        loaded_definitions = load_definitions(path)
        # Add or replace each def
        for name, expr in loaded_definitions.items():
            if name in user_definitions:
                delete_var(name)
            process_user(expr)
        list_vars(list(loaded_definitions.keys()))
        
    def save_vars(path: str):
        nonlocal user_definitions
        save_definitions(path, user_definitions)
        
    def process_command(expression: str):
        global FUNCTIONS, VARIABLES
        nonlocal user_definitions
        
        command_argv = expression.split(' ')
        command_argc = len(command_argv)

        if command_argc > 0:
            command = command_argv[0]
            if command == 'help':
                if command_argc != 1:
                    print(color(RED, '[error] Usage: help'))
                    return True
                print()
                print(color(CYAN + BOLD, '  Commands'))
                print(f'  {color(YELLOW, "list")}              List variables')
                print(f'  {color(YELLOW, "reset [name]")}      Reset variables')
                print(f'  {color(YELLOW, "load <file>")}       Load definitions')
                print(f'  {color(YELLOW, "save <file>")}       Save definitions')
                print(f'  {color(YELLOW, "mode <deg|rad>")}    Change angle mode')
                print(f'  {color(YELLOW, "hex <expression>")}  Format as hexadecimal')
                print(f'  {color(YELLOW, "bin <expression>")}  Format as binary')
                print(f'  {color(YELLOW, "clear")}             Clear the screen')
                print(f'  {color(YELLOW, "quit")}              Exit Calcuterm')
                print()
                return True
            elif command == CMD_QUIT:
                if command_argc != 1:
                    print(color(RED, f'[error] Usage: {CMD_QUIT}'))
                    return True
                print(color(GRAY, '\nExiting Calcuterm.'))
                return None
            elif command == CMD_RESET:
                if command_argc < 1 or command_argc > 2:
                    print(color(RED, f'[error] Usage: {CMD_RESET} <variable?>'))
                    return True
                # Reset one var if name given, otherwise reset all
                if command_argc == 2:
                    var_name = command_argv[1]
                    if var_name not in user_definitions:
                        raise KeyError(f'"{var_name}" is not a defined user variable')
                    delete_var(var_name)
                    print(color(GREEN, f'[ok] Reset {var_name}'))
                else:
                    # Delete all vars and user defs
                    user_definitions.clear()
                    reset_builtin()
                    print(color(GREEN, '[ok] Reset all variables'))
                return True
            elif command == CMD_LIST:
                if command_argc < 1 or command_argc > 2:
                    print(color(RED, f'[error] Usage: {CMD_LIST} <variable?>'))
                    return True
                # List one var if name given, otherwise list all
                if command_argc == 2:
                    var_name = command_argv[1]
                    if var_name not in user_definitions:
                        raise KeyError(f'"{var_name}" is not a defined user variable')
                    list_vars([var_name])
                else:
                    print()
                    if user_definitions:
                        print(color(CYAN, '  Variables'))
                        list_vars(list(user_definitions.keys()))
                    else:
                        print(color(GRAY, '  No variables defined'))
                    print()
                return True
            elif command == CMD_LOAD:
                if command_argc != 2:
                    print(color(RED, f'[error] Usage: {CMD_LOAD} <file_path>'))
                    return True
                path = command_argv[1]
                load_vars(path)
                print(color(GREEN, f'[ok] Loaded {path}'))
                return True
            elif command == CMD_SAVE:
                if command_argc != 2:
                    print(color(RED, f'[error] Usage: {CMD_SAVE} <file_path>'))
                    return True
                path = command_argv[1]
                save_vars(path)
                print(color(GREEN, f'[ok] Saved {path}'))
                return True
            elif command == CMD_CLEAR:
                if command_argc != 1:
                    print(color(RED, f'[error] Usage: {CMD_CLEAR}'))
                    return True
                subprocess.run(OS_CLEAR, shell=True)
                print_header()
                return True
            elif command == CMD_MODE:
                if command_argc != 2:
                    print(color(RED, f'[error] Usage: {CMD_MODE} <{"|".join(MODES.keys())}>'))
                    return True
                mode = command_argv[1]
                if mode not in MODES:
                    print(color(RED, f'[error] Invalid mode: "{mode}"'))
                    return True
                set_mode(MODES[mode])
                return True
            elif command in CMDS_FORMAT:
                expression = ' '.join(command_argv[1:])
                results = calculate(expression)
                format_func = CMDS_FORMAT[command]
                formatted_results = [format_func(r) for r in results]
                print(f'  {color(GREEN, "=")} {color(YELLOW, " ".join(formatted_results))}')
                return True
                
        return False
        
    if auto_path and os.path.exists(auto_path):
        load_vars(auto_path)

    result = False
    value = 0.0
    while True:
        try:
            prompt = f'{color(CYAN, ">")} '
            expression = input(prompt).strip()
            if not expression:
                continue
                
            result = process_command(expression)
            if result is None:
                break
            if result == True:
                continue

            # Process user-defined functions and variables
            result = process_user(expression)
            if result.success:
                value = result.value
            else:
                # Process normal evaluation
                results = calculate(expression)
                if len(results) == 1:
                    value = results[0]
                else:
                    value = f'[{", ".join(map(str, results))}]'
            
            # Print result
            print_output(value)
            

        except (KeyError, ValueError, ZeroDivisionError, OverflowError) as e:
            print(color(RED, f'[error] {e}'))

        except KeyboardInterrupt:
            print(color(GRAY, '\nExiting Calcuterm.'))
            break
    
    if auto_path:
        save_vars(auto_path)


if __name__ == "__main__":
    argc = len(sys.argv)
    auto_path = sys.argv[1] if argc >= 2 else None
    sandbox(auto_path)
