# InputGuardian

Ask for validated user input in one clean line of Python.

```python
from inputguardian import ask_choice, ask_float, ask_int

steps = ask_int("Number of steps", min=1)
seconds = ask_float("Time in seconds", greater_than=0)
option = ask_choice("Menu", ["a", "b", "c"])
```

If an answer isn't valid, the user is told why and asked again:

```text
Number of steps: lots
Must be a whole number, such as 7.
Number of steps: -3
Must be at least 1, you entered -3.
Number of steps: 5
```

InputGuardian needs Python 3.11 or later. It has no dependencies and is fully typed.

## Install

```bash
pip install git+https://github.com/Adillwma/InputGuardian
```

## Questions you can ask

| Function | Returns | Its own settings |
|---|---|---|
| `ask_int` | `int` | `min`, `max`, `greater_than`, `less_than` |
| `ask_float` | `float` | `min`, `max`, `greater_than`, `less_than` |
| `ask_text` | `str` | `min_length`, `max_length`, `pattern` |
| `ask_choice` | `str` | `choices`, `ignore_case` (on by default) |
| `ask_yes_no` | `bool` | |
| `ask_date` | `date` | `format`, `min`, `max` |
| `ask_email` | `str` | |
| `ask_path` | `Path` | `must_be`: `"existing"`, `"file"` or `"folder"` |
| `ask_password` | `str` | `min_length` |
| `ask` | anything | your own parsing function |

`min` and `max` include the limit itself. `greater_than` and `less_than` don't.

## Settings that work everywhere

| Setting | What it does |
|---|---|
| `default` | Returned when the user just presses Enter |
| `check` | Your own rule: return an error message, or `None` if the value is fine |
| `error` | Replaces the built-in error messages |
| `exit_on` | A word that raises `InputCancelled` |
| `max_attempts` | Raises `TooManyAttempts` after this many invalid answers |
| `input_fn`, `output_fn` | Replace `input` and `print`, for example in tests |

`ask_password` takes only `check`, `max_attempts`, `input_fn` and `output_fn`.

```python
def even(number: int) -> str | None:
    return "Must be even." if number % 2 else None


ask_int("Even number", check=even, default=2)
```

## Letting the user leave

```python
from inputguardian import InputCancelled, ask_choice

try:
    while True:
        option = ask_choice("Print", ["a", "b"], exit_on="q")
        print("Printing", option)
except InputCancelled:
    print("Goodbye")
```

`InputCancelled` is also raised if the input ends, such as with Ctrl+D or an empty pipe.
Ctrl+C raises `KeyboardInterrupt` as usual.

## Mistakes in your code

Settings that can't work, such as a minimum above the maximum or an exit word that is also
a valid answer, raise `ValueError` or `TypeError` before the user is asked anything.

## Checking text without asking

```python
from inputguardian.parsers import int_parser

parse_age = int_parser(min=0, max=120)
parse_age("42")  # 42
parse_age("-1")  # raises ValidationError
```

## Moving from version 1

The original script is in [`legacy/`](legacy). Version 2 doesn't keep its function names.

| Version 1 | Version 2 |
|---|---|
| `InAssist(text, em, 1, 0, 1, 10)` | `ask_int(text, min=1, max=10, error=em)` |
| `InAssist(text, em, 2)` | `ask_float(text, error=em)` |
| `InAssist(text, em, 3, 0, 'none', 'none', "abc")` | `ask_choice(text, ["a", "b", "c"], error=em)` |
| `back=1`, then compare the result with `'r'` | `exit_on="r"`, then catch `InputCancelled` |
| `InputGuardian(value, 1)` | `int_parser()(value)` |

## Developing

```bash
uv sync
uv run pytest
uv run ruff check
uv run pyright
```

Try the demo with `uv run examples/demo.py`.

## Licence

[MIT](LICENSE)
