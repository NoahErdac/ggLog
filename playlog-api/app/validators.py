"""
Domain validators and state-machine rules for PlayLog API.
"""
import math

VALID_STATUSES = {"backlog", "playing", "played"}

# Allowed state transitions:
# backlog -> playing, played (direct completion allowed if metrics provided)
# playing -> played, backlog (shelving a game back to backlog)
# played  -> playing (replaying a completed game)
ALLOWED_TRANSITIONS = {
    "backlog": {"playing", "played"},
    "playing": {"played", "backlog"},
    "played": {"playing"},
}


class ValidationError(ValueError):
    """Custom exception for domain validation errors (maps to HTTP 400/422)."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_title(title) -> str:
    """
    Validates game title.
    EP/BVA rules: Must be a non-empty string between 1 and 100 characters after trimming.
    """
    if not isinstance(title, str):
        raise ValidationError("Title must be a string.", 400)

    cleaned = title.strip()
    if len(cleaned) < 1:
        raise ValidationError("Title cannot be empty or whitespace.", 400)
    if len(cleaned) > 100:
        raise ValidationError("Title cannot exceed 100 characters.", 400)

    return cleaned


def validate_optional_text(value, field_name: str) -> str | None:
    """Validates optional metadata fields (platform, genre). Max 50 chars."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValidationError(f"{field_name} must be a string.", 400)

    cleaned = value.strip()
    if len(cleaned) == 0:
        return None
    if len(cleaned) > 50:
        raise ValidationError(f"{field_name} cannot exceed 50 characters.", 400)

    return cleaned


def validate_status(status) -> str:
    """Validates that a status string belongs to the allowed set."""
    if not isinstance(status, str) or status not in VALID_STATUSES:
        raise ValidationError(
            f"Invalid status. Must be one of: {', '.join(sorted(VALID_STATUSES))}.",
            400,
        )
    return status


def validate_hours(hours) -> float:
    """
    Validates play duration in hours.
    EP/BVA rules: Must be a finite numeric value (int/float, not bool), 0.0 <= hours <= 10000.0.
    """
    if isinstance(hours, bool) or not isinstance(hours, (int, float)):
        raise ValidationError("hours_played must be a number.", 422)

    hours_val = float(hours)
    if not math.isfinite(hours_val):
        raise ValidationError("hours_played must be a finite number.", 422)
    if hours_val < 0.0:
        raise ValidationError("hours_played cannot be negative.", 422)
    if hours_val > 10000.0:
        raise ValidationError("hours_played cannot exceed 10000.0.", 422)

    return round(hours_val, 2)

def validate_rating(rating) -> float:
    """
    Validates game completion rating.
    EP/BVA rules: Must be a finite numeric value (int/float, not bool), 1.0 <= rating <= 10.0.
    """
    if isinstance(rating, bool) or not isinstance(rating, (int, float)):
        raise ValidationError("rating must be a number.", 422)

    rating_val = float(rating)
    if not math.isfinite(rating_val):
        raise ValidationError("rating must be a finite number.", 422)
    if rating_val < 1.0 or rating_val > 10.0:
        raise ValidationError("rating must be between 1.0 and 10.0.", 422)

    return round(rating_val, 2)

def validate_state_transition(
    current_status: str,
    target_status: str,
    hours_played=None,
    rating=None,
) -> tuple[str, float | None, float | None]:
    """
    Enforces state-transition rules and required completion payload metrics.
    """
    validate_status(current_status)
    validate_status(target_status)

    if current_status == target_status:
        raise ValidationError(f"Game is already in '{current_status}' status.", 400)

    if target_status not in ALLOWED_TRANSITIONS[current_status]:
        raise ValidationError(
            f"Invalid state transition from '{current_status}' to '{target_status}'.",
            400,
        )

    if target_status == "played":
        if hours_played is None or rating is None:
            raise ValidationError(
                "Transitioning to 'played' requires both 'hours_played' and 'rating'.",
                422,
            )
        valid_hours = validate_hours(hours_played)
        valid_rating = validate_rating(rating)
        return target_status, valid_hours, valid_rating

    # For non-played targets (e.g., backlog or playing), reject stray completion metrics
    if hours_played is not None or rating is not None:
        raise ValidationError(
            f"hours_played and rating can only be set when transitioning to 'played'.",
            422,
        )

    return target_status, None, None