"""
Week 7: Black-Box Unit Testing (Equivalence Partitioning & Boundary-Value Analysis)
Targets app/validators.py in isolation.
"""

import pytest
from app.validators import (
    ValidationError,
    validate_hours,
    validate_optional_text,
    validate_rating,
    validate_state_transition,
    validate_status,
    validate_title,
)


# =====================================================================
# 1. Title Validation (EP & BVA: length 1..100)
# =====================================================================

@pytest.mark.positive
@pytest.mark.boundary
@pytest.mark.parametrize(
    "raw_title, expected",
    [
        ("A", "A"),                       # Lower valid boundary (length = 1)
        ("Hades", "Hades"),               # Nominal valid partition
        ("  Celeste  ", "Celeste"),       # Whitespace trimming
        ("X" * 100, "X" * 100),           # Upper valid boundary (length = 100)
    ],
)
def test_validate_title_valid_boundaries(raw_title, expected):
    assert validate_title(raw_title) == expected


@pytest.mark.negative
@pytest.mark.boundary
@pytest.mark.parametrize(
    "invalid_title",
    [
        "",              # Lower invalid boundary (length = 0)
        "    ",          # Whitespace only (length = 0 after strip)
        "X" * 101,       # Upper invalid boundary (length = 101)
        None,            # Invalid type partition
        12345,           # Invalid type partition (int)
        ["Elden Ring"],  # Invalid type partition (list)
    ],
)
def test_validate_title_invalid_partitions(invalid_title):
    with pytest.raises(ValidationError) as exc_info:
        validate_title(invalid_title)
    assert exc_info.value.status_code == 400


# =====================================================================
# 2. Optional Metadata Validation (EP & BVA: length 1..50 or None)
# =====================================================================

@pytest.mark.positive
@pytest.mark.boundary
@pytest.mark.parametrize(
    "raw_val, expected",
    [
        (None, None),
        ("", None),
        ("   ", None),
        ("P", "P"),                 # Boundary length = 1
        ("PC", "PC"),               # Nominal
        ("G" * 50, "G" * 50),       # Boundary length = 50
    ],
)
def test_validate_optional_text_valid(raw_val, expected):
    assert validate_optional_text(raw_val, "platform") == expected


@pytest.mark.negative
@pytest.mark.boundary
@pytest.mark.parametrize("invalid_val", ["G" * 51, 999, ["PC"]])
def test_validate_optional_text_invalid(invalid_val):
    with pytest.raises(ValidationError) as exc_info:
        validate_optional_text(invalid_val, "platform")
    assert exc_info.value.status_code == 400


# =====================================================================
# 3. Hours Played Validation (EP & BVA: 0.0 <= hours <= 10000.0)
# =====================================================================

@pytest.mark.positive
@pytest.mark.boundary
@pytest.mark.parametrize(
    "hours_input, expected",
    [
        (0, 0.0),               # On-point lower boundary (int)
        (0.0, 0.0),             # On-point lower boundary (float)
        (0.1, 0.1),             # Interior near lower boundary
        (45.556, 45.56),        # Nominal float (rounds to 2 decimal places)
        (10000.0, 10000.0),     # On-point upper boundary
    ],
)
def test_validate_hours_valid_boundaries(hours_input, expected):
    assert validate_hours(hours_input) == expected


@pytest.mark.negative
@pytest.mark.boundary
@pytest.mark.parametrize(
    "invalid_hours",
    [
        -0.01,          # Off-point below lower boundary
        -10,            # Invalid negative partition
        10000.01,       # Off-point above upper boundary
        "50",           # Invalid type (string)
        True,           # Invalid type (boolean subclass of int in Python!)
        None,           # Invalid type (None)
    ],
)
def test_validate_hours_invalid_partitions(invalid_hours):
    with pytest.raises(ValidationError) as exc_info:
        validate_hours(invalid_hours)
    assert exc_info.value.status_code == 422


# =====================================================================
# 4. Rating Validation (EP & BVA: 1.0 <= rating <= 10.0)
# =====================================================================

@pytest.mark.positive
@pytest.mark.boundary
@pytest.mark.parametrize(
    "rating_input, expected",
    [
        (1.0, 1.0),     # On-point lower boundary
        (1.1, 1.1),     # Just above lower boundary
        (7.5, 7.5),     # Nominal partition
        (9.9, 9.9),     # Just below upper boundary
        (10.0, 10.0),   # On-point upper boundary
        (8, 8.0),       # Integer input within valid partition
    ],
)
def test_validate_rating_valid_boundaries(rating_input, expected):
    assert validate_rating(rating_input) == expected


@pytest.mark.negative
@pytest.mark.boundary
@pytest.mark.parametrize(
    "invalid_rating",
    [
        0.9,            # Off-point below lower boundary
        0.0,            # Zero boundary
        -5.0,           # Negative partition
        10.1,           # Off-point above upper boundary
        15.0,           # High invalid partition
        "9.5",          # Non-numeric string
        False,          # Boolean
        None,           # Missing
    ],
)
def test_validate_rating_invalid_partitions(invalid_rating):
    with pytest.raises(ValidationError) as exc_info:
        validate_rating(invalid_rating)
    assert exc_info.value.status_code == 422


# =====================================================================
# 5. Status & State-Transition Unit Validation
# =====================================================================

@pytest.mark.positive
@pytest.mark.parametrize("status", ["backlog", "playing", "played"])
def test_validate_status_valid(status):
    assert validate_status(status) == status


@pytest.mark.negative
@pytest.mark.parametrize("bad_status", ["wishlist", "dropped", "", None, 123])
def test_validate_status_invalid(bad_status):
    with pytest.raises(ValidationError) as exc_info:
        validate_status(bad_status)
    assert exc_info.value.status_code == 400


@pytest.mark.positive
@pytest.mark.state_transition
@pytest.mark.parametrize(
    "curr, target, hours, rating, expected",
    [
        ("backlog", "playing", None, None, ("playing", None, None)),
        ("backlog", "played", 12.5, 8.5, ("played", 12.5, 8.5)),
        ("playing", "played", 0.0, 10.0, ("played", 0.0, 10.0)),
        ("playing", "backlog", None, None, ("backlog", None, None)),
        ("played", "playing", None, None, ("playing", None, None)),
    ],
)
def test_validate_state_transition_valid_paths(curr, target, hours, rating, expected):
    assert validate_state_transition(curr, target, hours, rating) == expected


@pytest.mark.negative
@pytest.mark.state_transition
@pytest.mark.parametrize(
    "curr, target, hours, rating, expected_code",
    [
        # Self-transitions (no-op rejected)
        ("backlog", "backlog", None, None, 400),
        ("playing", "playing", None, None, 400),
        ("played", "played", 20.0, 9.0, 400),
        # Disallowed transition: played -> backlog directly
        ("played", "backlog", None, None, 400),
        # Missing completion metrics when transitioning to played
        ("playing", "played", None, 8.0, 422),
        ("playing", "played", 15.0, None, 422),
        ("backlog", "played", None, None, 422),
        # Providing completion metrics when NOT transitioning to played
        ("backlog", "playing", 10.0, 8.0, 422),
        ("playing", "backlog", 5.0, None, 422),
    ],
)
def test_validate_state_transition_invalid_paths(
    curr, target, hours, rating, expected_code
):
    with pytest.raises(ValidationError) as exc_info:
        validate_state_transition(curr, target, hours, rating)
    assert exc_info.value.status_code == expected_code