# Calcuterm

## Usage

    python calc.py <auto_save_path.json?>
    
When a json file is passed into the program, it will automatically load and save user defined variables and functions to this file.

## Commands

"user definition" = user variable or user function

| Name | Description |
| --- | --- |
| `quit` | Quits the program. |
| `load <file.json>` | Loads all user definitions from the json file. Overwrites existing definitions if any. |
| `save <file.json>` | Saves all user definitions to the json file. |
| `reset` | Deletes all user definitions. |
| `reset <name>` | Deletes a specific user definition. |
| `list` | List all user definitions. |
| `list <name>` | List a specific user definition. |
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


