"""Weather data models."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class WeatherPoint(BaseModel):
    """Parsed 15-minute weather point."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    target_index: int
    target_time: datetime
    target_ts_ms: int
    temperature_2m_c: float | None = None
    cloud_cover_percent: float | None = None
    shortwave_radiation_wm2: float | None = None
    direct_radiation_wm2: float | None = None
    direct_normal_irradiance_wm2: float | None = None
    diffuse_radiation_wm2: float | None = None
    global_tilted_irradiance_wm2: float | None = None
    global_tilted_irradiance_instant_wm2: float | None = None
    weather_code: int | None = None
    is_day: int | None = None
    provider: str = "fixture"
    timezone: str
    raw_available: bool = True
    weather_data_status: str = "open_meteo"
    fallback_reason: str | None = None


class OpenMeteoRawRecord(BaseModel):
    """Raw Open-Meteo record shape reserved for later write phases."""

    model_config = ConfigDict(extra="forbid")

    site_id: str
    issue_ts_ms: int
    provider: str = "open-meteo"
    issue_time_iso: str
    fetched_at_ts_ms: int
    fetched_at_iso: str
    request_params_json: str
    http_status: int | None = None
    response_json: str | None = None
    response_sha256: str | None = None
    forecast_horizon_hours: int = 24
    interval_minutes: int = 15
    timezone: str
    model_version: str
    error_message: str | None = None
