"""Parsers: turn text into a checked value, without prompting anyone.

Each ``*_parser`` function checks its settings straight away, then returns a
function that takes a string and either returns the converted value or raises
``ValidationError``::

    parse_age = int_parser(min=0, max=120)
    parse_age("42")   # 42
    parse_age("-1")   # ValidationError: Must be at least 0, you entered -1.
"""

import math
import re
from collections.abc import Callable, Sequence
from datetime import date, datetime
from pathlib import Path
from typing import Literal

from .errors import ValidationError

Number = int | float

EXAMPLE_DATE = date(2025, 12, 31)


def int_parser(
    *,
    min: int | None = None,
    max: int | None = None,
    greater_than: int | None = None,
    less_than: int | None = None,
) -> Callable[[str], int]:
    """Accept whole numbers. ``min`` and ``max`` are inclusive."""
    _check_number_limits(min, max, greater_than, less_than, allowed=(int,))
    if greater_than is not None and less_than is not None and less_than - greater_than < 2:
        raise ValueError(f"no whole number is between {greater_than} and {less_than}")

    def parse(text: str) -> int:
        text = text.strip()
        try:
            if "_" in text:  # int() accepts "1_000"; people don't type that on purpose
                raise ValueError
            value = int(text)
        except ValueError:
            raise ValidationError("Must be a whole number, such as 7.") from None
        _check_in_range(value, min, max, greater_than, less_than)
        return value

    return parse


def float_parser(
    *,
    min: float | None = None,
    max: float | None = None,
    greater_than: float | None = None,
    less_than: float | None = None,
) -> Callable[[str], float]:
    """Accept finite numbers. ``min`` and ``max`` are inclusive."""
    _check_number_limits(min, max, greater_than, less_than, allowed=(int, float))

    def parse(text: str) -> float:
        text = text.strip()
        try:
            if "_" in text:
                raise ValueError
            value = float(text)
            if not math.isfinite(value):
                raise ValueError
        except ValueError:
            raise ValidationError("Must be a number, such as 2.5.") from None
        _check_in_range(value, min, max, greater_than, less_than)
        return value

    return parse


def text_parser(
    *,
    min_length: int = 1,
    max_length: int | None = None,
    pattern: str | None = None,
    strip: bool = True,
) -> Callable[[str], str]:
    """Accept text. ``pattern`` is a regular expression the whole text must match."""
    if min_length < 0:
        raise ValueError("min_length cannot be negative")
    if max_length is not None and max_length < min_length:
        raise ValueError(f"max_length ({max_length}) is below min_length ({min_length})")
    regex = re.compile(pattern) if pattern is not None else None

    def parse(text: str) -> str:
        # Messages never repeat the text, because this parser also handles passwords.
        if strip:
            text = text.strip()
        if not text and min_length > 0:
            raise ValidationError("Cannot be blank.")
        if len(text) < min_length:
            raise ValidationError(f"Must be at least {_characters(min_length)} long.")
        if max_length is not None and len(text) > max_length:
            raise ValidationError(f"Must be at most {_characters(max_length)} long.")
        if regex is not None and not regex.fullmatch(text):
            raise ValidationError("Is not in the expected format.")
        return text

    return parse


def choice_parser(choices: Sequence[str], *, ignore_case: bool = True) -> Callable[[str], str]:
    """Accept one of ``choices``, returned exactly as it is written there."""
    if isinstance(choices, str):
        raise TypeError(f"choices must be a list of options, such as {list(choices[:3])}")
    if not choices:
        raise ValueError("choices cannot be empty")

    def key(text: str) -> str:
        return text.casefold() if ignore_case else text

    options: dict[str, str] = {}
    for choice in choices:
        if not choice or choice != choice.strip():
            raise ValueError(f"choice {choice!r} is blank or has spaces around it")
        if key(choice) in options:
            raise ValueError(f"choice {choice!r} is a duplicate")
        options[key(choice)] = choice

    def parse(text: str) -> str:
        try:
            return options[key(text.strip())]
        except KeyError:
            raise ValidationError(f"Must be one of: {', '.join(options.values())}.") from None

    return parse


def yes_no_parser() -> Callable[[str], bool]:
    """Accept y, yes, n or no in any letter case."""
    answers = {"y": True, "yes": True, "n": False, "no": False}

    def parse(text: str) -> bool:
        try:
            return answers[text.strip().casefold()]
        except KeyError:
            raise ValidationError("Must be y or n.") from None

    return parse


def date_parser(
    *, format: str = "%Y-%m-%d", min: date | None = None, max: date | None = None
) -> Callable[[str], date]:
    """Accept a date in a ``strptime`` format. ``min`` and ``max`` are inclusive."""
    for name, limit in (("min", min), ("max", max)):
        if isinstance(limit, datetime):
            raise TypeError(f"{name} must be a date, not a datetime")
    if min is not None and max is not None and min > max:
        raise ValueError(f"min ({min}) is above max ({max})")
    example = EXAMPLE_DATE.strftime(format)
    if datetime.strptime(example, format).date() != EXAMPLE_DATE:
        raise ValueError(f"format {format!r} does not hold a full year, month and day")

    def parse(text: str) -> date:
        try:
            value = datetime.strptime(text.strip(), format).date()
        except ValueError:
            raise ValidationError(f"Must be a real date written like {example}.") from None
        if min is not None and value < min:
            raise ValidationError(f"Must be {min.strftime(format)} or later.")
        if max is not None and value > max:
            raise ValidationError(f"Must be {max.strftime(format)} or earlier.")
        return value

    return parse


_EMAIL = re.compile(
    r"[A-Z0-9!#$%&'*+/=?^_`{|}~-]+(\.[A-Z0-9!#$%&'*+/=?^_`{|}~-]+)*"
    r"@([A-Z0-9]([A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z0-9]([A-Z0-9-]{0,61}[A-Z0-9])",
    re.IGNORECASE | re.ASCII,
)


def email_parser() -> Callable[[str], str]:
    """Accept text shaped like an email address. It does not check that the mailbox exists."""

    def parse(text: str) -> str:
        text = text.strip()
        if len(text) > 254 or not _EMAIL.fullmatch(text):
            raise ValidationError("Must be an email address, such as name@example.com.")
        return text

    return parse


def path_parser(
    *, must_be: Literal["existing", "file", "folder"] | None = None
) -> Callable[[str], Path]:
    """Accept a file path, expanding ``~``. ``must_be`` checks what is on disk."""
    if must_be not in (None, "existing", "file", "folder"):
        raise ValueError(f"must_be cannot be {must_be!r}")

    def parse(text: str) -> Path:
        text = text.strip()
        if not text:
            raise ValidationError("Cannot be blank.")
        try:
            path = Path(text).expanduser()
            if must_be == "existing" and not path.exists():
                raise ValidationError(f"Nothing exists at {path}.")
            if must_be == "file" and not path.is_file():
                raise ValidationError(f"There is no file at {path}.")
            if must_be == "folder" and not path.is_dir():
                raise ValidationError(f"There is no folder at {path}.")
        except (OSError, RuntimeError):  # no permission, or an unknown ~user
            raise ValidationError("That path cannot be opened.") from None
        return path

    return parse


def _check_number_limits(
    min: Number | None,
    max: Number | None,
    greater_than: Number | None,
    less_than: Number | None,
    *,
    allowed: tuple[type, ...],
) -> None:
    limits = {"min": min, "max": max, "greater_than": greater_than, "less_than": less_than}
    for name, limit in limits.items():
        if limit is None:
            continue
        if isinstance(limit, bool) or not isinstance(limit, allowed):
            kind = "a whole number" if allowed == (int,) else "a number"
            raise TypeError(f"{name} must be {kind}, not {limit!r}")
        if isinstance(limit, float) and not math.isfinite(limit):
            raise ValueError(f"{name} must be a finite number, not {limit!r}")
    if min is not None and greater_than is not None:
        raise ValueError("use min or greater_than, not both")
    if max is not None and less_than is not None:
        raise ValueError("use max or less_than, not both")

    low = min if min is not None else greater_than
    high = max if max is not None else less_than
    if low is not None and high is not None:
        both_inclusive = min is not None and max is not None
        if low > high or (low == high and not both_inclusive):
            raise ValueError(f"no number fits between the limits {low} and {high}")


def _check_in_range(
    value: Number,
    min: Number | None,
    max: Number | None,
    greater_than: Number | None,
    less_than: Number | None,
) -> None:
    if min is not None and value < min:
        raise ValidationError(f"Must be at least {min}, you entered {value}.")
    if max is not None and value > max:
        raise ValidationError(f"Must be at most {max}, you entered {value}.")
    if greater_than is not None and value <= greater_than:
        raise ValidationError(f"Must be greater than {greater_than}, you entered {value}.")
    if less_than is not None and value >= less_than:
        raise ValidationError(f"Must be less than {less_than}, you entered {value}.")


def _characters(count: int) -> str:
    return "1 character" if count == 1 else f"{count} characters"
