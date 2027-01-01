"""Prompts: ask the user, explain what was wrong, and ask again."""

from collections.abc import Callable, Sequence
from datetime import date
from getpass import getpass
from pathlib import Path
from typing import Generic, Literal, TypedDict, TypeVar, Unpack

from .errors import InputCancelled, TooManyAttempts, ValidationError
from .parsers import (
    EXAMPLE_DATE,
    choice_parser,
    date_parser,
    email_parser,
    float_parser,
    int_parser,
    path_parser,
    text_parser,
    yes_no_parser,
)

T = TypeVar("T")


class Options(TypedDict, Generic[T], total=False):
    """Settings every ``ask`` function accepts, except ``ask_password``."""

    default: T | None
    """Returned when the user just presses Enter."""
    check: Callable[[T], str | None] | None
    """Your own rule: return an error message, or None if the value is fine."""
    error: str | None
    """Shown instead of the built-in error messages."""
    exit_on: str | None
    """A word, in any letter case, that raises ``InputCancelled``."""
    max_attempts: int | None
    """Raise ``TooManyAttempts`` after this many invalid answers."""
    input_fn: Callable[[str], str] | None
    """Used in place of ``input``."""
    output_fn: Callable[[str], object] | None
    """Used in place of ``print`` for error messages."""


def ask(prompt: str, parse: Callable[[str], T], **options: Unpack[Options[T]]) -> T:
    """Ask until ``parse`` accepts the answer, then return the parsed value.

    ``parse`` takes the typed text and raises ``ValueError`` to reject it, so
    many existing types work as they are: ``ask("ID", uuid.UUID)``.
    """
    return _ask(prompt, parse, options)


def ask_int(
    prompt: str,
    *,
    min: int | None = None,
    max: int | None = None,
    greater_than: int | None = None,
    less_than: int | None = None,
    **options: Unpack[Options[int]],
) -> int:
    """Ask for a whole number. ``min`` and ``max`` are inclusive."""
    parse = int_parser(min=min, max=max, greater_than=greater_than, less_than=less_than)
    _reject_exit_clash(parse, options)
    _reject_bad_default(parse, options)
    return _ask(prompt, parse, options)


def ask_float(
    prompt: str,
    *,
    min: float | None = None,
    max: float | None = None,
    greater_than: float | None = None,
    less_than: float | None = None,
    **options: Unpack[Options[float]],
) -> float:
    """Ask for a number. ``min`` and ``max`` are inclusive."""
    parse = float_parser(min=min, max=max, greater_than=greater_than, less_than=less_than)
    _reject_exit_clash(parse, options)
    _reject_bad_default(parse, options)
    default = options.get("default")
    if default is not None:
        options["default"] = float(default)
    return _ask(prompt, parse, options)


def ask_text(
    prompt: str,
    *,
    min_length: int = 1,
    max_length: int | None = None,
    pattern: str | None = None,
    **options: Unpack[Options[str]],
) -> str:
    """Ask for text. ``pattern`` is a regular expression the whole text must match."""
    parse = text_parser(min_length=min_length, max_length=max_length, pattern=pattern)
    _reject_bad_default(parse, options)
    return _ask(prompt, parse, options)


def ask_choice(
    prompt: str,
    choices: Sequence[str],
    *,
    ignore_case: bool = True,
    **options: Unpack[Options[str]],
) -> str:
    """Ask for one of ``choices``, returned exactly as it is written there."""
    parse = choice_parser(choices, ignore_case=ignore_case)
    exit_on = options.get("exit_on")
    if exit_on is not None and _normal(exit_on) in map(_normal, choices):
        raise ValueError(f"exit_on {exit_on!r} is also one of the choices")
    default = options.get("default")
    if default is not None and default not in choices:
        raise ValueError(f"default {default!r} is not one of the choices")
    return _ask(prompt, parse, options, hint="/".join(choices))


def ask_yes_no(prompt: str, **options: Unpack[Options[bool]]) -> bool:
    """Ask a yes or no question. Returns True for yes."""
    parse = yes_no_parser()
    _reject_exit_clash(parse, options)
    default = options.get("default")
    shown = None if default is None else "y" if default else "n"
    return _ask(prompt, parse, options, hint="y/n", default_text=shown)


def ask_date(
    prompt: str,
    *,
    format: str = "%Y-%m-%d",
    min: date | None = None,
    max: date | None = None,
    **options: Unpack[Options[date]],
) -> date:
    """Ask for a date in a ``strptime`` format. ``min`` and ``max`` are inclusive."""
    parse = date_parser(format=format, min=min, max=max)
    _reject_exit_clash(parse, options)
    default = options.get("default")
    shown = None if default is None else default.strftime(format)
    if shown is not None:
        _parse_setting("default", shown, parse)
    hint = f"like {EXAMPLE_DATE.strftime(format)}"
    return _ask(prompt, parse, options, hint=hint, default_text=shown)


def ask_email(prompt: str, **options: Unpack[Options[str]]) -> str:
    """Ask for an email address. It does not check that the mailbox exists."""
    parse = email_parser()
    _reject_bad_default(parse, options)
    return _ask(prompt, parse, options)


def ask_path(
    prompt: str,
    *,
    must_be: Literal["existing", "file", "folder"] | None = None,
    **options: Unpack[Options[Path]],
) -> Path:
    """Ask for a file path, expanding ``~``. ``must_be`` checks what is on disk."""
    return _ask(prompt, path_parser(must_be=must_be), options)


def ask_password(
    prompt: str = "Password",
    *,
    min_length: int = 1,
    check: Callable[[str], str | None] | None = None,
    max_attempts: int | None = None,
    input_fn: Callable[[str], str] | None = None,
    output_fn: Callable[[str], object] | None = None,
) -> str:
    """Ask for a password without showing it. Spaces around it are kept."""
    options: Options[str] = {
        "check": check,
        "max_attempts": max_attempts,
        "input_fn": input_fn or getpass,
        "output_fn": output_fn,
    }
    return _ask(prompt, text_parser(min_length=min_length, strip=False), options)


def _ask(
    prompt: str,
    parse: Callable[[str], T],
    options: Options[T],
    *,
    hint: str = "",
    default_text: str | None = None,
) -> T:
    default = options.get("default")
    check = options.get("check")
    error = options.get("error")
    exit_on = options.get("exit_on")
    max_attempts = options.get("max_attempts")
    # Looked up on each call, so replacing builtins.input in a test works.
    read = options.get("input_fn") or input
    write = options.get("output_fn") or print

    if max_attempts is not None and max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    if exit_on is not None and not exit_on.strip():
        raise ValueError("exit_on cannot be blank")
    if default is not None:
        problem = _run_check(check, default)
        if problem is not None:
            raise ValueError(f"default {default!r} fails the check: {problem}")
        if default_text is None:
            default_text = str(default)

    question = _question(prompt, hint, exit_on, default_text)
    attempts = 0
    while True:
        try:
            text = read(question)
        except EOFError as end:
            raise InputCancelled("the input ended before a valid answer") from end
        if exit_on is not None and _normal(text) == _normal(exit_on):
            raise InputCancelled("the user chose to exit")
        if default is not None and not text.strip():
            return default

        try:
            value = parse(text)
        except ValueError as rejected:
            problem = str(rejected)
        else:
            problem = _run_check(check, value)
            if problem is None:
                return value

        write(problem if error is None else error)
        attempts += 1
        if attempts == max_attempts:
            raise TooManyAttempts(f"no valid answer after {attempts} attempts")


def _run_check(check: Callable[[T], str | None] | None, value: T) -> str | None:
    if check is None:
        return None
    problem = check(value)
    # Catches the easy mistake of returning True or False.
    if problem is not None and not isinstance(problem, str):  # pyright: ignore[reportUnnecessaryIsInstance]
        raise TypeError(f"check must return an error message or None, not {problem!r}")
    return problem


def _question(prompt: str, hint: str, exit_on: str | None, default_text: str | None) -> str:
    question = prompt.rstrip().removesuffix(":")
    hints = [hint] if hint else []
    if exit_on is not None:
        hints.append(f"{exit_on} to exit")
    if hints:
        question += f" ({', '.join(hints)})"
    if default_text is not None:
        question += f" [{default_text}]"
    return question + ": "


def _normal(text: str) -> str:
    return text.strip().casefold()


def _reject_exit_clash(parse: Callable[[str], T], options: Options[T]) -> None:
    """Refuse an exit word that is also a valid answer, so neither can hide the other."""
    exit_on = options.get("exit_on")
    if exit_on is None:
        return
    try:
        parse(exit_on)
    except ValidationError:
        return
    raise ValueError(f"exit_on {exit_on!r} is also a valid answer")


def _reject_bad_default(parse: Callable[[str], T], options: Options[T]) -> None:
    default = options.get("default")
    if default is not None:
        _parse_setting("default", str(default), parse)


def _parse_setting(name: str, text: str, parse: Callable[[str], object]) -> None:
    try:
        parse(text)
    except ValidationError as problem:
        raise ValueError(f"{name} {text!r} is not a valid answer: {problem}") from None
