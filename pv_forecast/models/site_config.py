"""Configuration models."""

from __future__ import annotations

from typing import ClassVar

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class SiteConfig(BaseModel):
    """Single PV site configuration."""

    model_config = ConfigDict(extra="forbid")

    site_id: str
    timezone: str = "auto"
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    pv_capacity_kwp: float = Field(gt=0)
    inverter_rated_power_kw: float | None = Field(default=None, gt=0)
    panel_tilt_degree: float = Field(ge=0, le=90)
    panel_azimuth_compass_degree: float = Field(ge=0, lt=360)
    system_derate_factor: float = Field(gt=0, le=1.5)
    site_factor: float = Field(gt=0, le=2.0)


class ForecastConfig(BaseModel):
    """Forecast horizon and cadence configuration."""

    model_config = ConfigDict(extra="forbid")

    horizon_hours: int = Field(default=24, gt=0)
    interval_minutes: int = Field(default=15, gt=0)
    point_count: int = Field(default=96, gt=0)
    model_version: str = "pv-clearsky-openmeteo-v1"

    @model_validator(mode="after")
    def validate_point_count(self) -> ForecastConfig:
        expected_count = self.horizon_hours * 60 // self.interval_minutes
        if self.horizon_hours * 60 % self.interval_minutes != 0:
            msg = "forecast horizon must divide evenly by interval_minutes"
            raise ValueError(msg)
        if self.point_count != expected_count:
            msg = (
                "point_count must equal horizon_hours * 60 / interval_minutes "
                f"({expected_count})"
            )
            raise ValueError(msg)
        return self


class OpenMeteoConfig(BaseModel):
    """Open-Meteo request configuration.

    Phase 1 only uses this model for request parameter construction.
    """

    model_config = ConfigDict(extra="forbid")

    DEFAULT_MINUTELY_15_VARIABLES: ClassVar[list[str]] = [
        "temperature_2m",
        "cloud_cover",
        "shortwave_radiation",
        "direct_radiation",
        "direct_normal_irradiance",
        "diffuse_radiation",
        "global_tilted_irradiance",
        "global_tilted_irradiance_instant",
        "weather_code",
        "is_day",
    ]

    endpoint: str = "https://api.open-meteo.com/v1/forecast"
    provider: str = "open-meteo"
    request_timeout_seconds: float = Field(default=20, gt=0)
    max_attempts: int = Field(default=3, gt=0)
    minutely_15_variables: list[str] = Field(
        default_factory=lambda: OpenMeteoConfig.DEFAULT_MINUTELY_15_VARIABLES.copy()
    )


class TablestoreConfig(BaseModel):
    """Tablestore configuration.

    Phase 1 validates but does not use these values.
    """

    model_config = ConfigDict(extra="forbid")

    endpoint: str = "https://pvForecast.cn-shanghai.ots.aliyuncs.com"
    instance_name: str = "pvForecast"
    credentials_csv_path: str = "config/secrets/aliyun_tablestore_credentials.csv"
    create_tables_if_not_exists: bool = True


class AppConfig(BaseModel):
    """Top-level YAML configuration."""

    model_config = ConfigDict(extra="forbid")

    site: SiteConfig
    forecast: ForecastConfig = Field(default_factory=ForecastConfig)
    open_meteo: OpenMeteoConfig = Field(default_factory=OpenMeteoConfig)
    tablestore: TablestoreConfig = Field(default_factory=TablestoreConfig)

    @field_validator("site")
    @classmethod
    def ensure_site_id(cls, value: SiteConfig) -> SiteConfig:
        if not value.site_id.strip():
            msg = "site.site_id must not be blank"
            raise ValueError(msg)
        return value
