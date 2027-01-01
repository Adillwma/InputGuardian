"""Exceptions raised by InputGuardian.

Mistakes in the calling code (such as a minimum above the maximum) raise the
built-in ``ValueError`` or ``TypeError`` before the user is asked anything.
"""


class ValidationError(ValueError):
    """The text is not an acceptable answer. The message is written for the user."""


class InputCancelled(Exception):
    """The user typed the exit word, or the input stream ended."""


class TooManyAttempts(Exception):
    """The user gave ``max_attempts`` invalid answers."""
