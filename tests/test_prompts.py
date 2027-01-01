import builtins
import uuid
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

import pytest

import inputguardian.prompts
from inputguardian import (
    InputCancelled,
    TooManyAttempts,
    ask,
    ask_choice,
    ask_date,
    ask_email,
    ask_float,
    ask_int,
    ask_password,
    ask_path,
    ask_text,
    ask_yes_no,
)


class User:
    """Types the given answers, and records what was shown."""

    def __init__(self, *answers: str):
        self.answers = list(answers)
        self.questions: list[str] = []
        self.errors: list[str] = []

    def type(self, question: str) -> str:
        self.questions.append(question)
        if not self.answers:
            raise EOFError
        return self.answers.pop(0)

    @property
    def io(self) -> dict[str, Any]:
        return {"input_fn": self.type, "output_fn": self.errors.append}


def test_asks_again_with_a_specific_error_each_time():
    user = User("x", "-3", "5")
    assert ask_int("Steps", min=1, **user.io) == 5
    assert user.errors == [
        "Must be a whole number, such as 7.",
        "Must be at least 1, you entered -3.",
    ]


def test_uses_input_and_print_by_default(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    monkeypatch.setattr(builtins, "input", User("x", "5").type)
    assert ask_int("Steps") == 5
    assert capsys.readouterr().out == "Must be a whole number, such as 7.\n"


def test_question_text():
    user = User("a", "", "", "")
    ask_choice("Menu: ", ["a", "b"], exit_on="q", **user.io)
    ask_int("Steps", default=3, **user.io)
    ask_yes_no("Continue?", default=False, **user.io)
    ask_date("When", format="%d/%m/%Y", default=date(2024, 1, 2), **user.io)
    assert user.questions == [
        "Menu (a/b, q to exit): ",
        "Steps [3]: ",
        "Continue? (y/n) [n]: ",
        "When (like 31/12/2025) [02/01/2024]: ",
    ]


def test_every_kind_of_question(tmp_path: Path):
    assert ask_float("?", **User("0.5").io) == 0.5
    assert ask_text("?", **User("hi").io) == "hi"
    assert ask_email("?", **User("a@example.com").io) == "a@example.com"
    assert ask_path("?", must_be="folder", **User(str(tmp_path)).io) == tmp_path
    assert ask_date("?", **User("2024-01-02").io) == date(2024, 1, 2)
    assert ask_yes_no("?", **User("y").io) is True


def test_default_keeps_its_type():
    assert ask_yes_no("?", default=False, **User("").io) is False
    assert ask_int("?", default=0, **User("  ").io) == 0
    result = ask_float("?", default=1, **User("").io)
    assert isinstance(result, float)


def test_exit_word_ignores_case():
    for word in ("q", " Q "):
        with pytest.raises(InputCancelled, match="chose to exit"):
            ask_int("?", exit_on="q", **User(word).io)


def test_end_of_input_cancels():
    with pytest.raises(InputCancelled, match="input ended"):
        ask_int("?", **User().io)


def test_ctrl_c_is_left_alone():
    def interrupt(_: str) -> str:
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        ask_int("?", input_fn=interrupt)


def test_max_attempts():
    user = User("x", "y", "5")
    with pytest.raises(TooManyAttempts):
        ask_int("?", max_attempts=2, **user.io)
    assert len(user.errors) == 2
    assert ask_int("?", max_attempts=2, **User("x", "5").io) == 5


def test_custom_check_and_error():
    def even(number: int) -> str | None:
        return "Must be even." if number % 2 else None

    user = User("3", "4")
    assert ask_int("?", check=even, **user.io) == 4
    assert user.errors == ["Must be even."]

    user = User("x", "3", "4")
    ask_int("?", check=even, error="Nope", **user.io)
    assert user.errors == ["Nope", "Nope"]


def test_custom_parser():
    value = uuid.uuid4()
    user = User("x", str(value))
    assert ask("ID", uuid.UUID, **user.io) == value
    assert len(user.errors) == 1


def test_bugs_in_a_custom_parser_are_not_hidden():
    def broken(text: str) -> int:
        raise TypeError("bug")

    with pytest.raises(TypeError, match="bug"):
        ask("?", broken, **User("1").io)


def test_password_is_hidden_and_keeps_spaces(monkeypatch: pytest.MonkeyPatch):
    user = User("abc", " secret ")
    monkeypatch.setattr(inputguardian.prompts, "getpass", user.type)
    assert ask_password(min_length=6, output_fn=user.errors.append) == " secret "
    assert user.errors == ["Must be at least 6 characters long."]


BAD_SETTINGS: list[tuple[type[Exception], Callable[..., object], dict[str, Any]]] = [
    (ValueError, ask_int, {"min": 5, "default": 1}),
    (ValueError, ask_int, {"exit_on": "0"}),
    (ValueError, ask_int, {"exit_on": " "}),
    (ValueError, ask_int, {"max_attempts": 0}),
    (ValueError, ask_int, {"default": 1, "check": lambda _: "no"}),  # pyright: ignore
    (TypeError, ask_int, {"default": 1, "check": lambda _: True}),  # pyright: ignore
    (ValueError, ask_text, {"default": "ab", "min_length": 3}),
    (ValueError, ask_yes_no, {"exit_on": "N"}),
    (ValueError, ask_date, {"default": date(2020, 1, 1), "min": date(2024, 1, 1)}),
    (ValueError, ask_choice, {"choices": ["Q"], "exit_on": "q", "ignore_case": False}),
    (ValueError, ask_choice, {"choices": ["a"], "default": "b"}),
]


@pytest.mark.parametrize(("error", "function", "settings"), BAD_SETTINGS)
def test_bad_settings_fail_before_asking(
    error: type[Exception], function: Callable[..., object], settings: dict[str, Any]
):
    user = User("5")
    with pytest.raises(error):
        function("?", **settings, **user.io)
    assert user.questions == []


def test_exit_word_may_be_an_out_of_range_number():
    with pytest.raises(InputCancelled):
        ask_int("?", min=1, exit_on="0", **User("0").io)
