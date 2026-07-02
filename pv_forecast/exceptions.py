"""Domain-specific exceptions."""


class PVForecastError(Exception):
    """Base error for the PV forecast MVP."""


class ConfigError(PVForecastError):
    """Raised when configuration cannot be loaded or validated."""


class TimezoneError(PVForecastError):
    """Raised when a timezone cannot be resolved or validated."""


class WeatherParsingError(PVForecastError):
    """Raised when fixture/Open-Meteo-like weather data cannot be parsed."""


class ForecastGenerationError(PVForecastError):
    """Raised when forecast point generation fails."""


class PhaseNotImplementedError(PVForecastError):
    """Raised when a later-phase behavior is requested in Phase 1."""
