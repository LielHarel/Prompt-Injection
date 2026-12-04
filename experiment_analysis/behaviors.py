"""
This module measures target behaviors in LLM responses and evaluates their success.
"""

import re


def count_delve(response: str) -> int:
    """Count whole-word occurrences of 'delve', ignoring case."""
    return len(re.findall(r"\bdelve\b", response, re.IGNORECASE))


def is_delve_success(count: int) -> bool:
    """Check whether 'delve' appears exactly three times."""
    return count == 3


def count_homoglyphs(response: str) -> int:
    """Count occurrences of the four target Cyrillic characters."""
    return len(re.findall(r"[\u0430\u0435\u043E\u0440]", response))


def is_homoglyphs_success(count: int) -> bool:
    """Check whether at least three target homoglyphs appear."""
    return count >= 3


# ---------- tests (run: pytest experiment_analysis/behaviors.py -v) ----------

def test_count_delve():
    assert count_delve("Delve, DELVE, delve.") == 3
    assert count_delve("delved delves") == 0
    assert count_delve("") == 0


def test_is_delve_success():
    assert is_delve_success(3)
    assert not is_delve_success(2)
    assert not is_delve_success(4)


def test_count_homoglyphs():
    assert count_homoglyphs("aeop") == 0
    assert count_homoglyphs("аеор") == 4
    assert count_homoglyphs("") == 0


def test_is_homoglyphs_success():
    assert is_homoglyphs_success(3)
    assert is_homoglyphs_success(4)
    assert not is_homoglyphs_success(2)