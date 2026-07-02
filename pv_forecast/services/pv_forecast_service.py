"""PV forecast generation service."""

from __future__ import annotations

from datetime import datetime

from pv_forecast.algorithms.clearsky import ClearSkyPoint
from pv_forecast.exceptions import ForecastGenerationError
from pv_forecast.models.forecast import ForecastPoint
from pv_forecast.models.site_config import ForecastConfig, SiteConfig
from pv_forecast.models.weather import WeatherPoint
from pv_forecast.utils.math_utils import clamp
from pv_forecast.utils.time_utils import horizon_minutes


class PVForecastService:
    """Generate PV forecast points from weather and clear-sky baseline."""

    def generate_forecast(
        self,
        site: SiteConfig,
        forecast: ForecastConfig,
        issue_time: datetime,
        weather_points: list[WeatherPoint],
        clear_sky_points: list[ClearSkyPoint],
    ) -> list[ForecastPoint]:
        """Generate exactly one forecast point for each weather point."""

        if len(weather_points) != len(clear_sky_points):
            msg = "weather_points and clear_sky_points must have the same length"
            raise ForecastGenerationError(msg)

        cap_kw = site.inverter_rated_power_kw or site.pv_capacity_kwp
        results: list[ForecastPoint] = []

        for weather, clear_sky in zip(weather_points, clear_sky_points, strict=True):
            weather_factor, weather_source = self._weather_factor(weather, clear_sky)
            temperature_factor = self._temperature_factor(weather)
            weather_adjusted_poa = clear_sky.clear_sky_poa_wm2 * weather_factor
            is_forced_night = weather.is_day == 0
            is_solar_night = (
                clear_sky.solar_elevation <= 0 or clear_sky.clear_sky_poa_wm2 <= 0
            )

            if is_forced_night or is_solar_night:
                forecast_power = 0.0
            else:
                raw_power = (
                    clear_sky.clear_sky_power_kw
                    * weather_factor
                    * temperature_factor
                    * site.system_derate_factor
                    * site.site_factor
                )
                forecast_power = clamp(raw_power, 0.0, cap_kw)

            forecast_mode = (
                "clear_sky_fallback"
                if weather_source == "clear_sky" or weather.weather_data_status == "fallback"
                else "open_meteo_adjusted"
            )
            confidence = self._confidence_score(weather, weather_source)

            results.append(
                ForecastPoint(
                    target_index=weather.target_index,
                    target_time=weather.target_time,
                    target_ts_ms=weather.target_ts_ms,
                    target_time_iso=weather.target_time.isoformat(),
                    horizon_minutes=horizon_minutes(issue_time, weather.target_time),
                    forecast_power_kw=round(forecast_power, 6),
                    forecast_energy_kwh=round(
                        forecast_power * forecast.interval_minutes / 60.0, 6
                    ),
                    clear_sky_power_kw=round(clear_sky.clear_sky_power_kw, 6),
                    clear_sky_poa_wm2=round(clear_sky.clear_sky_poa_wm2, 6),
                    clear_sky_ghi_wm2=round(clear_sky.clear_sky_ghi_wm2, 6),
                    weather_adjusted_poa_wm2=round(weather_adjusted_poa, 6),
                    weather_factor=round(weather_factor, 6),
                    weather_factor_source=weather_source,
                    temperature_factor=round(temperature_factor, 6),
                    solar_elevation=round(clear_sky.solar_elevation, 6),
                    confidence_score=confidence,
                    forecast_mode=forecast_mode,
                    weather_data_status=weather.weather_data_status,
                    fallback_reason=weather.fallback_reason,
                )
            )

        return results

    @staticmethod
    def _weather_factor(weather: WeatherPoint, clear_sky: ClearSkyPoint) -> tuple[float, str]:
        if (
            weather.global_tilted_irradiance_instant_wm2 is not None
            and clear_sky.clear_sky_poa_wm2 > 0
        ):
            return (
                clamp(
                    weather.global_tilted_irradiance_instant_wm2
                    / clear_sky.clear_sky_poa_wm2,
                    0.0,
                    1.10,
                ),
                "global_tilted_irradiance_instant",
            )
        if (
            weather.global_tilted_irradiance_wm2 is not None
            and clear_sky.clear_sky_poa_wm2 > 0
        ):
            return (
                clamp(
                    weather.global_tilted_irradiance_wm2 / clear_sky.clear_sky_poa_wm2,
                    0.0,
                    1.10,
                ),
                "global_tilted_irradiance",
            )
        if weather.shortwave_radiation_wm2 is not None and clear_sky.clear_sky_ghi_wm2 > 0:
            return (
                clamp(
                    weather.shortwave_radiation_wm2 / clear_sky.clear_sky_ghi_wm2,
                    0.0,
                    1.10,
                ),
                "shortwave_radiation",
            )
        if weather.cloud_cover_percent is not None:
            return (
                clamp(1.0 - 0.75 * weather.cloud_cover_percent / 100.0, 0.05, 1.0),
                "cloud_cover",
            )
        return 1.0, "clear_sky"

    @staticmethod
    def _temperature_factor(weather: WeatherPoint) -> float:
        if weather.temperature_2m_c is None:
            return 1.0
        return clamp(1.0 - 0.004 * max(0.0, weather.temperature_2m_c - 25.0), 0.85, 1.05)

    @staticmethod
    def _confidence_score(weather: WeatherPoint, weather_source: str) -> float:
        if weather_source in {
            "global_tilted_irradiance_instant",
            "global_tilted_irradiance",
        }:
            if weather.temperature_2m_c is not None and weather.is_day is not None:
                return 0.90
            return 0.75
        if weather_source == "shortwave_radiation":
            return 0.75
        if weather_source == "cloud_cover":
            return 0.60
        return 0.30
