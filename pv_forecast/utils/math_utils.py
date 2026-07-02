"""Math helpers."""


def clamp(value: float, minimum: float, maximum: float) -> float:
    """Clamp a float to an inclusive range."""

    return max(minimum, min(maximum, value))
