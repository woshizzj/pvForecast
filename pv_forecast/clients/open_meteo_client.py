"""Open-Meteo Forecast API client for live dry-run."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import httpx
from tenacity import Retrying, retry_if_exception_type, stop_after_attempt, wait_exponential

from pv_forecast.models.site_config import ForecastConfig, OpenMeteoConfig, SiteConfig
from pv_forecast.utils.solar_geometry import compass_to_open_meteo_azimuth
from pv_forecast.utils.time_utils import ensure_timezone_aware


@dataclass(frozen=True)
class OpenMeteoFetchResult:
    """Result from a live Open-Meteo fetch attempt."""

    success: bool
    payload: dict[str, Any] | None = None
    request_params: dict[str, str | float | int] | None = None
    request_point_count: int | None = None
    returned_fields: list[str] = field(default_factory=list)
    attempted_point_counts: list[int] = field(default_factory=list)
    attempted_variable_sets: list[list[str]] = field(default_factory=list)
    http_status: int | None = None
    error_message: str | None = None
    fallback_reason: str | None = None


class OpenMeteoClient:
    """Build and execute Open-Meteo Forecast API requests."""

    def __init__(self, config: OpenMeteoConfig, http_client: httpx.Client | None = None) -> None:
        self.config = config
        self._http_client = http_client

    def build_request_params(
        self,
        site: SiteConfig,
        forecast: ForecastConfig,
        resolved_timezone: str,
        point_count: int | None = None,
        minutely_15_variables: list[str] | None = None,
    ) -> dict[str, str | float | int]:
        """Build request parameters."""

        open_meteo_azimuth = compass_to_open_meteo_azimuth(site.panel_azimuth_compass_degree)
        return {
            "latitude": site.latitude,
            "longitude": site.longitude,
            "timezone": resolved_timezone,
            "forecast_minutely_15": point_count or forecast.point_count,
            "tilt": site.panel_tilt_degree,
            "azimuth": open_meteo_azimuth,
            "minutely_15": ",".join(minutely_15_variables or self.config.minutely_15_variables),
        }

    def fetch_forecast(
        self,
        site: SiteConfig,
        forecast: ForecastConfig,
        resolved_timezone: str,
        forecast_start: datetime,
    ) -> OpenMeteoFetchResult:
        """Fetch a live forecast, trying larger 15-minute windows when needed."""

        attempted_counts: list[int] = []
        attempted_variable_sets: list[list[str]] = []
        last_error: str | None = None
        last_status: int | None = None

        for point_count in self._point_count_attempts(forecast.point_count):
            attempted_counts.append(point_count)
            for variable_set in self._variable_set_attempts():
                attempted_variable_sets.append(variable_set)
                params = self.build_request_params(
                    site,
                    forecast,
                    resolved_timezone,
                    point_count=point_count,
                    minutely_15_variables=variable_set,
                )
                try:
                    response = self._get(params)
                except (httpx.HTTPError, ValueError) as exc:
                    last_error = str(exc)
                    continue

                last_status = response.status_code
                try:
                    payload = response.json()
                except ValueError as exc:
                    last_error = f"Open-Meteo returned non-JSON response: {exc}"
                    continue

                if response.status_code >= 400 or payload.get("error") is True:
                    last_error = self._error_message(response.status_code, payload)
                    continue

                usable_points = self._usable_point_count(payload, forecast_start, resolved_timezone)
                if usable_points < forecast.point_count:
                    last_error = (
                        f"Open-Meteo returned {usable_points} usable points after "
                        f"forecast_start; {forecast.point_count} required"
                    )
                    break

                returned_fields = self._returned_fields(payload)
                return OpenMeteoFetchResult(
                    success=True,
                    payload=payload,
                    request_params=params,
                    request_point_count=point_count,
                    returned_fields=returned_fields,
                    attempted_point_counts=attempted_counts,
                    attempted_variable_sets=attempted_variable_sets,
                    http_status=response.status_code,
                )

        return OpenMeteoFetchResult(
            success=False,
            attempted_point_counts=attempted_counts,
            attempted_variable_sets=attempted_variable_sets,
            http_status=last_status,
            error_message=last_error or "Open-Meteo request failed",
            fallback_reason="open_meteo_request_failed",
        )

    def _get(self, params: dict[str, str | float | int]) -> httpx.Response:
        retryer = Retrying(
            stop=stop_after_attempt(self.config.max_attempts),
            wait=wait_exponential(multiplier=0.25, min=0.25, max=2.0),
            retry=retry_if_exception_type(
                (
                    httpx.ConnectError,
                    httpx.ReadTimeout,
                    httpx.ConnectTimeout,
                    httpx.RemoteProtocolError,
                )
            ),
            reraise=True,
        )
        for attempt in retryer:
            with attempt:
                return self._request_once(params)
        msg = "Open-Meteo retry loop exhausted"
        raise RuntimeError(msg)

    def _request_once(self, params: dict[str, str | float | int]) -> httpx.Response:
        if self._http_client is not None:
            response = self._http_client.get(self.config.endpoint, params=params)
        else:
            with httpx.Client(timeout=self.config.request_timeout_seconds) as client:
                response = client.get(self.config.endpoint, params=params)
        if response.status_code >= 500:
            response.raise_for_status()
        return response

    def _point_count_attempts(self, configured_count: int) -> list[int]:
        attempts = [configured_count, 104, 120]
        return list(dict.fromkeys(attempts))

    def _variable_set_attempts(self) -> list[list[str]]:
        variables = self.config.minutely_15_variables
        attempts = [
            variables,
            [item for item in variables if item != "global_tilted_irradiance_instant"],
            [
                item
                for item in variables
                if item
                not in {
                    "global_tilted_irradiance_instant",
                    "global_tilted_irradiance",
                }
            ],
            [
                item
                for item in variables
                if item
                in {
                    "temperature_2m",
                    "cloud_cover",
                    "shortwave_radiation",
                    "weather_code",
                    "is_day",
                }
            ],
            [item for item in variables if item in {"cloud_cover", "temperature_2m", "is_day"}],
        ]
        unique_attempts: list[list[str]] = []
        seen: set[tuple[str, ...]] = set()
        for attempt in attempts:
            key = tuple(attempt)
            if attempt and key not in seen:
                seen.add(key)
                unique_attempts.append(attempt)
        return unique_attempts

    @staticmethod
    def _usable_point_count(
        payload: dict[str, Any],
        forecast_start: datetime,
        timezone_name: str,
    ) -> int:
        minutely = payload.get("minutely_15")
        if not isinstance(minutely, dict):
            return 0
        raw_times = minutely.get("time")
        if not isinstance(raw_times, list):
            return 0
        if not raw_times:
            return 0
        parsed_times = [
            ensure_timezone_aware(datetime.fromisoformat(str(raw_time)), timezone_name)
            for raw_time in raw_times
        ]
        window_start = forecast_start.astimezone(parsed_times[0].tzinfo)
        return sum(target_time >= window_start for target_time in parsed_times)

    @staticmethod
    def _returned_fields(payload: dict[str, Any]) -> list[str]:
        minutely = payload.get("minutely_15")
        if not isinstance(minutely, dict):
            return []
        return sorted(field_name for field_name in minutely if field_name != "time")

    @staticmethod
    def _error_message(status_code: int, payload: dict[str, Any]) -> str:
        reason = payload.get("reason") or payload.get("error") or "unknown error"
        return f"Open-Meteo rejected request: HTTP {status_code}: {reason}"
