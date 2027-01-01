import math
from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

from inputguardian import ValidationError
from inputguardian.parsers import (
    choice_parser,
    date_parser,
    email_parser,
    float_parser,
    int_parser,
    path_parser,
    text_parser,
    yes_no_parser,
)


@given(st.integers())
def test_int_round_trip(number: int):
    assert int_parser()(f" {number} ") == number


@given(st.floats(allow_nan=False, allow_infinity=False))
def test_float_round_trip(number: float):
    assert float_parser()(str(number)) == number


@given(st.text())
def test_any_text_is_either_in_range_or_a_validation_error(text: str):
    for parse in (int_parser(min=1, max=10), float_parser(min=1, max=10)):
        try:
            value = parse(text)
        except ValidationError:
            continue
        assert 1 <= value <= 10


@pytest.mark.parametrize("text", ["", " ", "abc", "5.0", "1_000", "1,000"])
def test_int_rejects(text: str):
    with pytest.raises(ValidationError, match="whole number"):
        int_parser()(text)


@pytest.mark.parametrize("text", ["", "abc", "nan", "inf", "-inf", "1e999", "1_0.5", "1,5"])
def test_float_rejects(text: str):
    with pytest.raises(ValidationError, match="Must be a number"):
        float_parser()(text)


def test_number_limits():
    inclusive = int_parser(min=1, max=3)
    assert [inclusive("1"), inclusive("3")] == [1, 3]
    with pytest.raises(ValidationError, match="at least 1, you entered -3"):
        inclusive("-3")
    with pytest.raises(ValidationError, match="at most 3, you entered 4"):
        inclusive("4")

    exclusive = float_parser(greater_than=0, less_than=1)
    assert exclusive("0.5") == 0.5
    with pytest.raises(ValidationError, match="greater than 0"):
        exclusive("0")
    with pytest.raises(ValidationError, match="less than 1"):
        exclusive("1")


def test_choice():
    parse = choice_parser(["Apple", "Pear"])
    assert parse(" aPPLE ") == "Apple"
    for text in ("", "App", "ApplePear"):
        with pytest.raises(ValidationError, match="Must be one of: Apple, Pear"):
            parse(text)
    with pytest.raises(ValidationError):
        choice_parser(["Apple"], ignore_case=False)("apple")
    assert choice_parser(["a", "A"], ignore_case=False)("A") == "A"


def test_text():
    assert text_parser()("  hi ") == "hi"
    assert text_parser(strip=False)("  hi ") == "  hi "
    assert text_parser(min_length=0)("") == ""
    assert text_parser(pattern=r"[A-Z]{2}\d")("AB1") == "AB1"
    for parse, text, message in [
        (text_parser(), "  ", "blank"),
        (text_parser(min_length=3), "ab", "at least 3 characters"),
        (text_parser(max_length=1), "ab", "at most 1 character "),
        (text_parser(pattern=r"[A-Z]{2}\d"), "AB12", "expected format"),
    ]:
        with pytest.raises(ValidationError, match=message):
            parse(text)


@pytest.mark.parametrize(
    ("text", "answer"), [("y", True), ("YES", True), (" n ", False), ("No", False)]
)
def test_yes_no(text: str, answer: bool):
    assert yes_no_parser()(text) is answer


def test_yes_no_rejects():
    with pytest.raises(ValidationError):
        yes_no_parser()("maybe")


def test_date():
    assert date_parser()("2024-02-29") == date(2024, 2, 29)
    assert date_parser(format="%d/%m/%Y")("01/02/2024") == date(2024, 2, 1)
    with pytest.raises(ValidationError, match="like 2025-12-31"):
        date_parser()("2023-02-29")
    limited = date_parser(min=date(2024, 1, 1), max=date(2024, 12, 31))
    with pytest.raises(ValidationError, match="2024-01-01 or later"):
        limited("2023-12-31")
    with pytest.raises(ValidationError, match="2024-12-31 or earlier"):
        limited("2025-01-01")


@pytest.mark.parametrize("text", ["a@example.com", "first.last+tag@mail.example.co.uk"])
def test_email_accepts(text: str):
    assert email_parser()(text) == text


@pytest.mark.parametrize(
    "text", ["", "a", "a@b", "@example.com", "a@@example.com", "a..b@example.com", "a b@c.com"]
)
def test_email_rejects(text: str):
    with pytest.raises(ValidationError):
        email_parser()(text)


def test_path(tmp_path: Path):
    file = tmp_path / "file.txt"
    file.touch()
    assert path_parser(must_be="file")(str(file)) == file
    assert path_parser(must_be="folder")(str(tmp_path)) == tmp_path
    assert path_parser(must_be="existing")(str(file)) == file
    assert path_parser()("~") == Path.home()
    for parse, path in [
        (path_parser(must_be="file"), tmp_path),
        (path_parser(must_be="folder"), file),
        (path_parser(must_be="existing"), tmp_path / "missing"),
    ]:
        with pytest.raises(ValidationError):
            parse(str(path))
    with pytest.raises(ValidationError, match="blank"):
        path_parser()(" ")


BAD_SETTINGS: list[tuple[type[Exception], Callable[..., object], dict[str, Any]]] = [
    (TypeError, int_parser, {"min": "5"}),
    (TypeError, int_parser, {"min": 1.5}),
    (TypeError, int_parser, {"min": True}),
    (ValueError, int_parser, {"min": 10, "max": 1}),
    (ValueError, int_parser, {"min": 1, "greater_than": 1}),
    (ValueError, int_parser, {"max": 1, "less_than": 1}),
    (ValueError, int_parser, {"greater_than": 1, "less_than": 2}),
    (ValueError, float_parser, {"min": 1, "less_than": 1}),
    (ValueError, float_parser, {"min": math.nan}),
    (ValueError, text_parser, {"min_length": -1}),
    (ValueError, text_parser, {"min_length": 5, "max_length": 2}),
    (TypeError, choice_parser, {"choices": "abc"}),
    (ValueError, choice_parser, {"choices": []}),
    (ValueError, choice_parser, {"choices": ["a", "A"]}),
    (ValueError, choice_parser, {"choices": ["a", " b"]}),
    (ValueError, date_parser, {"format": "%Y-%m"}),
    (TypeError, date_parser, {"min": datetime(2024, 1, 1)}),
    (ValueError, date_parser, {"min": date(2025, 1, 1), "max": date(2024, 1, 1)}),
    (ValueError, path_parser, {"must_be": "fil"}),
]


@pytest.mark.parametrize(("error", "factory", "settings"), BAD_SETTINGS)
def test_bad_settings_fail_before_any_input(
    error: type[Exception], factory: Callable[..., object], settings: dict[str, Any]
):
    with pytest.raises(error) as caught:
        factory(**settings)
    assert not isinstance(caught.value, ValidationError)
