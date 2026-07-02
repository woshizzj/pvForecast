"""Solar geometry helper functions."""


def normalize_to_minus_180_180(angle_degree: float) -> float:
    """Normalize an angle to [-180, 180)."""

    normalized = (angle_degree + 180.0) % 360.0 - 180.0
    if normalized == -0.0:
        return 0.0
    return normalized


def compass_to_open_meteo_azimuth(panel_azimuth_compass_degree: float) -> float:
    """Convert compass azimuth to Open-Meteo's south-origin convention."""

    return normalize_to_minus_180_180(panel_azimuth_compass_degree - 180.0)
