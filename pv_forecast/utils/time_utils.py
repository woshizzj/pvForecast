"""Timezone-aware time utilities."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from timezonefinder import TimezoneFinder

from pv_forecast.exceptions import TimezoneError


def resolve_timezone(timezone_name: str, latitude: float, longitude: float) -> str:
    """Resolve configured timezone to an IANA timezone name."""

    if timezone_name == "auto":
        resolved = TimezoneFinder().timezone_at(lat=latitude, lng=longitude)
        if resolved is None:
            msg = f"Unable to auto-detect timezone for latitude={latitude}, longitude={longitude}"
            raise TimezoneError(msg)
        timezone_name = resolved

    try:
        ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError as exc:
        msg = f"Invalid IANA timezone: {timezone_name}"
        raise TimezoneError(msg) from exc

    return timezone_name


def ensure_timezone_aware(value: datetime, timezone_name: str) -> datetime:
    """Attach or convert to a named timezone."""

    zone = ZoneInfo(timezone_name)
    if value.tzinfo is None:
        return value.replace(tzinfo=zone)
    return value.astimezone(zone)


def ceil_to_next_interval(value: datetime, interval_minutes: int) -> datetime:
    """Ceil a timezone-aware datetime to the next interval boundary."""

    if value.tzinfo is None:
        msg = "value must be timezone-aware"
        raise ValueError(msg)

    base = value.replace(second=0, microsecond=0)
    minutes_to_add = (-base.minute) % interval_minutes
    if minutes_to_add == 0 and (value.second != 0 or value.microsecond != 0):
        minutes_to_add = interval_minutes
    return base + timedelta(minutes=minutes_to_add)


def generate_target_times(
    forecast_start: datetime, point_count: int, interval_minutes: int
) -> list[datetime]:
    """Generate equally-spaced target times."""

    if forecast_start.tzinfo is None:
        msg = "forecast_start must be timezone-aware"
        raise ValueError(msg)
    return [
        forecast_start + timedelta(minutes=index * interval_minutes)
        for index in range(point_count)
    ]


def utc_epoch_ms(value: datetime) -> int:
    """Convert a timezone-aware datetime to UTC epoch milliseconds."""

    if value.tzinfo is None:
        msg = "value must be timezone-aware"
        raise ValueError(msg)
    return int(value.astimezone(UTC).timestamp() * 1000)


def horizon_minutes(issue_time: datetime, target_time: datetime) -> int:
    """Calculate whole-minute horizon from issue time."""

    return int((target_time - issue_time).total_seconds() // 60)
