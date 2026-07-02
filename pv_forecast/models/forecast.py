"""Forecast data models."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ForecastPoint(BaseModel):
    """PV forecast point."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    target_index: int
    target_time: datetime
    target_ts_ms: int
    target_time_iso: str
    horizon_minutes: int
    forecast_power_kw: float
    forecast_energy_kwh: float
    clear_sky_power_kw: float
    clear_sky_poa_wm2: float
    clear_sky_ghi_wm2: float
    weather_adjusted_poa_wm2: float
    weather_factor: float
    weather_factor_source: str
    temperature_factor: float
    solar_elevation: float
    confidence_score: float
    forecast_mode: str
    weather_data_status: str
    fallback_reason: str | None = None


class RunSummary(BaseModel):
    """Dry-run summary."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    site_id: str
    resolved_timezone: str
    issue_time: datetime
    forecast_start: datetime
    forecast_end: datetime
    point_count: int
    max_forecast_power_kw: float
    total_forecast_energy_kwh: float
    weather_provider: str
    forecast_mode: str
    requested_weather_point_count: int | None = None
    returned_weather_fields: list[str] = Field(default_factory=list)
    weather_data_status: str | None = None
    field_degradation_used: bool = False
    fallback_reason: str | None = None
