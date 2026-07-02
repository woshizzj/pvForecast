from copy import deepcopy

from pv_forecast.algorithms.clearsky import ClearSkyCalculator
from pv_forecast.services.pv_forecast_service import PVForecastService
from pv_forecast.services.weather_ingestion_service import WeatherParser
from pv_forecast.utils.time_utils import ceil_to_next_interval


def _forecast_from_payload(app_config, resolved_timezone, issue_time, payload):
    forecast_start = ceil_to_next_interval(issue_time, app_config.forecast.interval_minutes)
    weather_points = WeatherParser().parse(
        payload,
        forecast_start,
        app_config.forecast.point_count,
        resolved_timezone,
        "fixture",
    )
    clear_sky = ClearSkyCalculator().calculate(
        app_config.site,
        [point.target_time for point in weather_points],
        resolved_timezone,
    )
    return PVForecastService().generate_forecast(
        app_config.site,
        app_config.forecast,
        issue_time,
        weather_points,
        clear_sky,
    )


def _daytime_point(forecasts):
    return next(point for point in forecasts if point.solar_elevation > 10)


def test_forecast_generates_96_points_and_caps_power(
    app_config, resolved_timezone, issue_time, fixture_payload
):
    forecasts = _forecast_from_payload(app_config, resolved_timezone, issue_time, fixture_payload)

    assert len(forecasts) == 96
    assert max(point.forecast_power_kw for point in forecasts) <= 10.0
    assert "-999999" not in str([point.model_dump() for point in forecasts])


def test_nighttime_forecast_power_is_zero(
    app_config, resolved_timezone, issue_time, fixture_payload
):
    forecasts = _forecast_from_payload(app_config, resolved_timezone, issue_time, fixture_payload)

    assert any(point.solar_elevation <= 0 and point.forecast_power_kw == 0 for point in forecasts)


def test_missing_gti_instant_falls_back_to_gti(
    app_config, resolved_timezone, issue_time, fixture_payload
):
    payload = deepcopy(fixture_payload)
    payload["minutely_15"].pop("global_tilted_irradiance_instant")

    forecasts = _forecast_from_payload(app_config, resolved_timezone, issue_time, payload)

    assert _daytime_point(forecasts).weather_factor_source == "global_tilted_irradiance"


def test_missing_gti_falls_back_to_shortwave(
    app_config, resolved_timezone, issue_time, fixture_payload
):
    payload = deepcopy(fixture_payload)
    payload["minutely_15"].pop("global_tilted_irradiance_instant")
    payload["minutely_15"].pop("global_tilted_irradiance")

    forecasts = _forecast_from_payload(app_config, resolved_timezone, issue_time, payload)

    assert _daytime_point(forecasts).weather_factor_source == "shortwave_radiation"


def test_missing_shortwave_falls_back_to_cloud_cover(
    app_config, resolved_timezone, issue_time, fixture_payload
):
    payload = deepcopy(fixture_payload)
    payload["minutely_15"].pop("global_tilted_irradiance_instant")
    payload["minutely_15"].pop("global_tilted_irradiance")
    payload["minutely_15"].pop("shortwave_radiation")

    forecasts = _forecast_from_payload(app_config, resolved_timezone, issue_time, payload)

    assert _daytime_point(forecasts).weather_factor_source == "cloud_cover"


def test_missing_temperature_uses_factor_one(
    app_config, resolved_timezone, issue_time, fixture_payload
):
    payload = deepcopy(fixture_payload)
    payload["minutely_15"].pop("temperature_2m")

    forecasts = _forecast_from_payload(app_config, resolved_timezone, issue_time, payload)

    assert _daytime_point(forecasts).temperature_factor == 1.0


def test_missing_is_day_uses_solar_elevation(
    app_config, resolved_timezone, issue_time, fixture_payload
):
    payload = deepcopy(fixture_payload)
    payload["minutely_15"].pop("is_day")

    forecasts = _forecast_from_payload(app_config, resolved_timezone, issue_time, payload)

    assert any(point.solar_elevation <= 0 and point.forecast_power_kw == 0 for point in forecasts)
    assert any(point.solar_elevation > 10 and point.forecast_power_kw > 0 for point in forecasts)


def test_weather_code_missing_does_not_affect_forecast(
    app_config, resolved_timezone, issue_time, fixture_payload
):
    payload = deepcopy(fixture_payload)
    payload["minutely_15"].pop("weather_code")

    forecasts = _forecast_from_payload(app_config, resolved_timezone, issue_time, payload)

    assert len(forecasts) == 96


def test_open_meteo_failure_clear_sky_fallback(
    app_config, resolved_timezone, issue_time, target_times
):
    weather_points = WeatherParser().build_fallback_points(target_times, resolved_timezone)
    clear_sky = ClearSkyCalculator().calculate(app_config.site, target_times, resolved_timezone)

    forecasts = PVForecastService().generate_forecast(
        app_config.site,
        app_config.forecast,
        issue_time,
        weather_points,
        clear_sky,
    )

    assert len(forecasts) == 96
    daytime = _daytime_point(forecasts)
    assert daytime.weather_factor == 1.0
    assert daytime.temperature_factor == 1.0
    assert daytime.confidence_score == 0.30
    assert daytime.forecast_mode == "clear_sky_fallback"
