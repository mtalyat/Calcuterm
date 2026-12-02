# Calcuterm

## Usage

    python calc.py <auto_save_path.json?>
    
When a json file is passed into the program, it will automatically load and save user defined variables and functions to this file.

## Arrays

Calcuterm supports array literals with square brackets:

```text
x = [1, 2, 3]
sum(x)      -> 6
mean(x)     -> 2
max(x)      -> 3
[1, 2, 3] * 2 -> [2, 4, 6]
[[1, 2], [3, 4]] @ [[5], [6]] -> [[17], [39]]
seed(42)
randvec(3, 0, 10) -> [6.39..., 0.25..., 2.75...]
randmat(2, 2, -1, 1) -> [[...], [...]]
```

You can still pass values directly as separate arguments (for example `sum(1, 2, 3)`).

## Commands

"user definition" = user variable or user function

| Name | Description |
| --- | --- |
| `help` | Lists the available sandbox commands. |
| `quit` | Quits the program. |
| `load <file.json>` | Loads all user definitions from the json file. Overwrites existing definitions if any. |
| `save <file.json>` | Saves all user definitions to the json file. |
| `reset` | Deletes all user definitions. |
| `reset <name>` | Deletes a specific user definition. |
| `list` | List all user definitions. |
| `list <name>` | List a specific user definition. |
| `clear` | Clears the screen. |
| `mode <deg|rad>` | Sets the angle mode to degrees or radians. Defaults to radians. |
| `hex <expression>` | Prints the result of the expression as a hexidecimal number. |
| `bin <expression>` | Prints the result of the expression as a binary number. |

## Built-in

### Variables

| Name | Value | Description |
| --- | --- | --- |
| pi | 3.1415... | math.pi |
| e | 2.7182... | math.e |
| tau | 6.2813... | math.tau |
| phi | 1.6180... | (1 + sqrt(5)) / 2 |
| inf | inf | math.inf |
| nan | nan | math.nan |
| d2r | 0.01745... | Constant to convert degrees to radians. |
| r2d | 57.2857... | Constant to convert radians to degrees. |

### Functions

#### Basic
| Name | Args | Description |
| --- | --- | --- |
| `abs` | 1 | Absolute value |
| `min` | 1+ | Minimum value |
| `max` | 1+ | Maximum value |
| `sum` | 1+ | Sum of values |
| `round` | 1-2 | Round to nearest integer or decimal places |
| `pow` | 2-3 | Power function (x^y or pow(x,y,z)) |
| `divmod` | 2 | Returns quotient and remainder |
| `clamp` | 3 | Clamps value between min and max |
| `sign` | 1 | Returns -1, 0, or 1 for the sign |

#### Powers and Roots
| Name | Args | Description |
| --- | --- | --- |
| `sqrt` | 1 | Square root |
| `isqrt` | 1 | Integer square root |
| `exp` | 1 | e raised to the power (e^x) |
| `exp2` | 1 | 2 raised to the power (2^x) |
| `expm1` | 1 | e^x - 1 |

#### Logarithms
| Name | Args | Description |
| --- | --- | --- |
| `log` | 1-2 | Natural logarithm or logarithm with base |
| `log2` | 1 | Base-2 logarithm |
| `log10` | 1 | Base-10 logarithm |
| `log1p` | 1 | log(1 + x) |

#### Trigonometry
| Name | Args | Description |
| --- | --- | --- |
| `sin` | 1 | Sine |
| `cos` | 1 | Cosine |
| `tan` | 1 | Tangent |
| `asin` | 1 | Inverse sine |
| `acos` | 1 | Inverse cosine |
| `atan` | 1 | Inverse tangent |
| `atan2` | 2 | Two-argument inverse tangent |

#### Hyperbolic
| Name | Args | Description |
| --- | --- | --- |
| `sinh` | 1 | Hyperbolic sine |
| `cosh` | 1 | Hyperbolic cosine |
| `tanh` | 1 | Hyperbolic tangent |
| `asinh` | 1 | Inverse hyperbolic sine |
| `acosh` | 1 | Inverse hyperbolic cosine |
| `atanh` | 1 | Inverse hyperbolic tangent |

#### Angle Conversion
| Name | Args | Description |
| --- | --- | --- |
| `degrees` | 1 | Convert radians to degrees |
| `radians` | 1 | Convert degrees to radians |

#### Rounding and Fractions
| Name | Args | Description |
| --- | --- | --- |
| `ceil` | 1 | Ceiling (round up) |
| `floor` | 1 | Floor (round down) |
| `trunc` | 1 | Truncate to integer |
| `modf` | 1 | Returns fractional and integer parts |
| `frexp` | 1 | Returns mantissa and exponent |
| `ldexp` | 2 | Returns x * 2^i |

#### Arithmetic Helpers
| Name | Args | Description |
| --- | --- | --- |
| `fmod` | 2 | Floating-point remainder |
| `remainder` | 2 | IEEE remainder |
| `copysign` | 2 | Returns magnitude of x with sign of y |
| `hypot` | 1+ | Euclidean distance |
| `nextafter` | 2 | Next floating-point value after x towards y |
| `ulp` | 1 | Unit in the last place |

#### Factorials and Combinatorics
| Name | Args | Description |
| --- | --- | --- |
| `factorial` | 1 | Factorial n! |
| `comb` | 2 | Combinations (n choose k) |
| `perm` | 2 | Permutations |
| `gcd` | 2+ | Greatest common divisor |
| `lcm` | 2+ | Least common multiple |

#### Floating-Point Utilities
| Name | Args | Description |
| --- | --- | --- |
| `isfinite` | 1 | Check if finite |
| `isinf` | 1 | Check if infinite |
| `isnan` | 1 | Check if NaN |
| `isclose` | 2-4 | Check if values are close |
| `fsum` | 1+ | Accurate sum of floating-point values |
| `prod` | 1+ | Product of values |

#### Statistics
| Name | Args | Description |
| --- | --- | --- |
| `mean` | 1+ | Arithmetic mean |
| `fmean` | 1+ | Floating-point mean |
| `median` | 1+ | Median value |
| `median_low` | 1+ | Median (lower value if even count) |
| `median_high` | 1+ | Median (higher value if even count) |
| `mode` | 1+ | Most common value |
| `variance` | 2+ | Sample variance |
| `pvariance` | 1+ | Population variance |
| `stdev` | 2+ | Sample standard deviation |
| `pstdev` | 1+ | Population standard deviation |
| `geomean` | 1+ | Geometric mean |
| `harmonic` | 1+ | Harmonic mean |

#### Special Functions
| Name | Args | Description |
| --- | --- | --- |
| `gamma` | 1 | Gamma function |
| `lgamma` | 1 | Natural log of absolute value of gamma function |
| `erf` | 1 | Error function |
| `erfc` | 1 | Complementary error function |

#### Interpolation
| Name | Args | Description |
| --- | --- | --- |
| `lerp` | 3 | Linear interpolation between a and b by t |

#### Random
| Name | Args | Description |
| --- | --- | --- |
| `seed` | 1 | Seeds the random generator for repeatable output |
| `rand` | 0-2 | Random float in [0,1), [0,max], or [min,max] |
| `randint` | 2 | Random integer in [min,max] |
| `randvec` | 1-3 | Random vector by length, with optional range |
| `randmat` | 2-4 | Random matrix by rows/cols, with optional range |

## Operators

| Name | Type | Description | Example |
| --- | --- | --- | --- |
| `or` | Logical | Logical OR | `1 or 0` |
| `and` | Logical | Logical AND | `1 and 1` |
| `not` | Logical | Logical NOT | `not 0` |
| `==` | Comparison | Equals | `5 == 5` |
| `!=` | Comparison | Not equals | `5 != 3` |
| `<` | Comparison | Less than | `3 < 5` |
| `<=` | Comparison | Less than or equal | `3 <= 5` |
| `>` | Comparison | Greater than | `5 > 3` |
| `>=` | Comparison | Greater than or equal | `5 >= 3` |
| `\|` | Bitwise | Bitwise OR | `5 \| 3` |
| `^` | Bitwise | Bitwise XOR | `5 ^ 3` |
| `&` | Bitwise | Bitwise AND | `5 & 3` |
| `<<` | Bitwise | Left shift | `5 << 1` |
| `>>` | Bitwise | Right shift | `5 >> 1` |
| `+` | Arithmetic | Addition | `5 + 3` |
| `-` | Arithmetic | Subtraction | `5 - 3` |
| `*` | Arithmetic | Multiplication | `5 * 3` |
| `@` | Arithmetic | Matrix/vector multiplication | `[[1,2],[3,4]] @ [[5],[6]]` |
| `/` | Arithmetic | Division | `5 / 3` |
| `//` | Arithmetic | Floor division | `5 // 3` |
| `%` | Arithmetic | Modulo | `5 % 3` |
| `u+` | Unary | Unary plus | `+5` |
| `u-` | Unary | Unary minus | `-5` |
| `~` | Unary | Bitwise NOT | `~5` |
| `**` | Power | Exponentiation | `5 ** 3` |

