"""Fixture weather provider and Open-Meteo-like parser for Phase 1."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Protocol
from zoneinfo import ZoneInfo

from pv_forecast.exceptions import WeatherParsingError
from pv_forecast.models.weather import WeatherPoint
from pv_forecast.utils.time_utils import ensure_timezone_aware, utc_epoch_ms


class WeatherProvider(Protocol):
    """Weather provider protocol."""

    provider_name: str

    def get_weather_payload(self, target_times: list[datetime]) -> dict[str, object]:
        """Return an Open-Meteo-like payload."""


class FixtureWeatherProvider:
    """Deterministic fixture weather provider for Phase 1 dry-run."""

    provider_name = "fixture"

    def get_weather_payload(self, target_times: list[datetime]) -> dict[str, object]:
        times: list[str] = []
        temperature: list[float] = []
        cloud_cover: list[float] = []
        shortwave: list[float] = []
        direct: list[float] = []
        dni: list[float] = []
        diffuse: list[float] = []
        gti: list[float] = []
        gti_instant: list[float] = []
        weather_code: list[int] = []
        is_day: list[int] = []

        for target_time in target_times:
            hour_decimal = (
                target_time.hour + target_time.minute / 60 + target_time.second / 3600
            )
            daylight_shape = max(0.0, math.sin(math.pi * (hour_decimal - 6.0) / 12.0))
            clouds = 20.0 + 25.0 * max(0.0, math.sin(math.pi * hour_decimal / 24.0))
            cloud_factor = 1.0 - 0.45 * clouds / 100.0
            ghi = max(0.0, 900.0 * daylight_shape * cloud_factor)
            tilted = max(0.0, 820.0 * daylight_shape * cloud_factor)

            times.append(target_time.isoformat())
            temperature.append(round(16.0 + 14.0 * daylight_shape, 2))
            cloud_cover.append(round(clouds, 2))
            shortwave.append(round(ghi, 2))
            direct.append(round(ghi * 0.62, 2))
            dni.append(round(ghi * 0.78, 2))
            diffuse.append(round(ghi * 0.28, 2))
            gti.append(round(tilted, 2))
            gti_instant.append(round(tilted * 1.02, 2))
            weather_code.append(1 if clouds < 35 else 3)
            is_day.append(1 if daylight_shape > 0 else 0)

        return {
            "minutely_15": {
                "time": times,
                "temperature_2m": temperature,
                "cloud_cover": cloud_cover,
                "shortwave_radiation": shortwave,
                "direct_radiation": direct,
                "direct_normal_irradiance": dni,
                "diffuse_radiation": diffuse,
                "global_tilted_irradiance": gti,
                "global_tilted_irradiance_instant": gti_instant,
                "weather_code": weather_code,
                "is_day": is_day,
            }
        }


class WeatherParser:
    """Parse Open-Meteo-like minutely_15 payloads into WeatherPoint objects."""

    FIELD_MAP = {
        "temperature_2m": "temperature_2m_c",
        "cloud_cover": "cloud_cover_percent",
        "shortwave_radiation": "shortwave_radiation_wm2",
        "direct_radiation": "direct_radiation_wm2",
        "direct_normal_irradiance": "direct_normal_irradiance_wm2",
        "diffuse_radiation": "diffuse_radiation_wm2",
        "global_tilted_irradiance": "global_tilted_irradiance_wm2",
        "global_tilted_irradiance_instant": "global_tilted_irradiance_instant_wm2",
        "weather_code": "weather_code",
        "is_day": "is_day",
    }

    def parse(
        self,
        payload: dict[str, object],
        forecast_start: datetime,
        point_count: int,
        timezone_name: str,
        provider: str,
    ) -> list[WeatherPoint]:
        """Parse payload and select the first 96 points in the forecast window."""

        minutely = payload.get("minutely_15")
        if not isinstance(minutely, dict):
            msg = "Open-Meteo payload missing minutely_15"
            raise WeatherParsingError(msg)

        raw_times = minutely.get("time")
        if not isinstance(raw_times, list):
            msg = "Open-Meteo payload missing minutely_15.time"
            raise WeatherParsingError(msg)

        parsed_times = [
            ensure_timezone_aware(datetime.fromisoformat(str(raw_time)), timezone_name)
            for raw_time in raw_times
        ]
        zone = ZoneInfo(timezone_name)
        window_start = forecast_start.astimezone(zone)
        selected_indexes = [
            index for index, target_time in enumerate(parsed_times) if target_time >= window_start
        ][:point_count]

        if len(selected_indexes) < point_count:
            msg = (
                f"Open-Meteo payload has {len(selected_indexes)} usable points; "
                f"{point_count} required"
            )
            raise WeatherParsingError(msg)

        missing_optional = any(field_name not in minutely for field_name in self.FIELD_MAP)
        points: list[WeatherPoint] = []

        for target_index, source_index in enumerate(selected_indexes):
            target_time = parsed_times[source_index].astimezone(zone)
            values: dict[str, object] = {}
            for source_field, model_field in self.FIELD_MAP.items():
                value = self._optional_value(minutely, source_field, source_index)
                if value is not None:
                    values[model_field] = value
                else:
                    missing_optional = True

            weather_data_status = "partial" if missing_optional else "open_meteo"
            points.append(
                WeatherPoint(
                    target_index=target_index,
                    target_time=target_time,
                    target_ts_ms=utc_epoch_ms(target_time),
                    provider=provider,
                    timezone=timezone_name,
                    raw_available=True,
                    weather_data_status=weather_data_status,
                    **values,
                )
            )

        return points

    def build_fallback_points(
        self,
        target_times: list[datetime],
        timezone_name: str,
        provider: str = "fixture",
        fallback_reason: str = "open_meteo_request_failed",
    ) -> list[WeatherPoint]:
        """Build fallback points without numeric weather fields."""

        zone = ZoneInfo(timezone_name)
        return [
            WeatherPoint(
                target_index=index,
                target_time=target_time.astimezone(zone),
                target_ts_ms=utc_epoch_ms(target_time),
                provider=provider,
                timezone=timezone_name,
                raw_available=False,
                weather_data_status="fallback",
                fallback_reason=fallback_reason,
            )
            for index, target_time in enumerate(target_times)
        ]

    @staticmethod
    def _optional_value(
        minutely: dict[str, object], field_name: str, source_index: int
    ) -> float | int | None:
        values = minutely.get(field_name)
        if not isinstance(values, list) or source_index >= len(values):
            return None
        value = values[source_index]
        if value is None:
            return None
        if field_name in {"weather_code", "is_day"}:
            return int(value)
        return float(value)
