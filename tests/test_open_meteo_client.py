from __future__ import annotations

from datetime import timedelta

import httpx

from pv_forecast.clients.open_meteo_client import OpenMeteoClient


def test_open_meteo_client_builds_request_params(app_config, resolved_timezone):
    client = OpenMeteoClient(app_config.open_meteo)

    params = client.build_request_params(app_config.site, app_config.forecast, resolved_timezone)

    assert params["latitude"] == app_config.site.latitude
    assert params["longitude"] == app_config.site.longitude
    assert params["timezone"] == "Australia/Adelaide"
    assert params["forecast_minutely_15"] == 96
    assert params["azimuth"] == -180
    assert "global_tilted_irradiance_instant" in str(params["minutely_15"])


def test_open_meteo_fetch_forecast_succeeds_with_96_points(
    app_config, resolved_timezone, target_times
):
    forecast_start = target_times[0]

    def handler(request: httpx.Request) -> httpx.Response:
        point_count = int(request.url.params["forecast_minutely_15"])
        payload = _payload(
            forecast_start,
            point_count,
            request.url.params["minutely_15"].split(","),
        )
        return httpx.Response(200, json=payload, request=request)

    client = OpenMeteoClient(
        app_config.open_meteo.model_copy(update={"max_attempts": 1}),
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    result = client.fetch_forecast(
        app_config.site,
        app_config.forecast,
        resolved_timezone,
        forecast_start,
    )

    assert result.success is True
    assert result.request_point_count == 96
    assert "global_tilted_irradiance_instant" in result.returned_fields


def test_open_meteo_fetch_forecast_tries_104_when_96_is_insufficient(
    app_config, resolved_timezone, target_times
):
    forecast_start = target_times[0]
    requested_counts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        point_count = int(request.url.params["forecast_minutely_15"])
        requested_counts.append(point_count)
        first_time = forecast_start - timedelta(minutes=15) if point_count == 96 else forecast_start
        payload = _payload(first_time, point_count, request.url.params["minutely_15"].split(","))
        return httpx.Response(200, json=payload, request=request)

    client = OpenMeteoClient(
        app_config.open_meteo.model_copy(update={"max_attempts": 1}),
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    result = client.fetch_forecast(
        app_config.site,
        app_config.forecast,
        resolved_timezone,
        forecast_start,
    )

    assert result.success is True
    assert result.request_point_count == 104
    assert requested_counts[:2] == [96, 104]


def test_open_meteo_fetch_forecast_reduces_rejected_variable_set(
    app_config, resolved_timezone, target_times
):
    forecast_start = target_times[0]

    def handler(request: httpx.Request) -> httpx.Response:
        variables = request.url.params["minutely_15"].split(",")
        if "global_tilted_irradiance_instant" in variables:
            return httpx.Response(
                400,
                json={"error": True, "reason": "Variable not valid"},
                request=request,
            )
        payload = _payload(forecast_start, 96, variables)
        return httpx.Response(200, json=payload, request=request)

    client = OpenMeteoClient(
        app_config.open_meteo.model_copy(update={"max_attempts": 1}),
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    result = client.fetch_forecast(
        app_config.site,
        app_config.forecast,
        resolved_timezone,
        forecast_start,
    )

    assert result.success is True
    assert "global_tilted_irradiance_instant" not in result.returned_fields
    assert "global_tilted_irradiance" in result.returned_fields


def test_open_meteo_fetch_forecast_failure_returns_fallback_result(
    app_config, resolved_timezone, target_times
):
    forecast_start = target_times[0]

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": True}, request=request)

    client = OpenMeteoClient(
        app_config.open_meteo.model_copy(update={"max_attempts": 1}),
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    result = client.fetch_forecast(
        app_config.site,
        app_config.forecast,
        resolved_timezone,
        forecast_start,
    )

    assert result.success is False
    assert result.fallback_reason == "open_meteo_request_failed"


def _payload(start_time, point_count: int, fields: list[str]) -> dict[str, object]:
    times = [
        (start_time + timedelta(minutes=15 * index)).isoformat()
        for index in range(point_count)
    ]
    minutely: dict[str, object] = {"time": times}
    values: dict[str, list[float] | list[int]] = {
        "temperature_2m": [22.0] * point_count,
        "cloud_cover": [20.0] * point_count,
        "shortwave_radiation": [600.0] * point_count,
        "direct_radiation": [400.0] * point_count,
        "direct_normal_irradiance": [500.0] * point_count,
        "diffuse_radiation": [120.0] * point_count,
        "global_tilted_irradiance": [620.0] * point_count,
        "global_tilted_irradiance_instant": [640.0] * point_count,
        "weather_code": [1] * point_count,
        "is_day": [1] * point_count,
    }
    for field_name in fields:
        if field_name in values:
            minutely[field_name] = values[field_name]
    return {"minutely_15": minutely}
