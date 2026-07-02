from pv_forecast.services.weather_ingestion_service import WeatherParser
from pv_forecast.utils.time_utils import ceil_to_next_interval


def test_weather_parser_returns_96_points(
    app_config, resolved_timezone, issue_time, fixture_payload
):
    points = WeatherParser().parse(
        fixture_payload,
        ceil_to_next_interval(issue_time, app_config.forecast.interval_minutes),
        app_config.forecast.point_count,
        resolved_timezone,
        "fixture",
    )

    assert len(points) == 96
    assert points[0].provider == "fixture"
    assert points[0].weather_data_status == "open_meteo"


def test_weather_parser_omits_missing_weather_code(
    app_config, resolved_timezone, issue_time, fixture_payload
):
    fixture_payload["minutely_15"].pop("weather_code")

    points = WeatherParser().parse(
        fixture_payload,
        ceil_to_next_interval(issue_time, app_config.forecast.interval_minutes),
        app_config.forecast.point_count,
        resolved_timezone,
        "fixture",
    )

    assert len(points) == 96
    assert all(point.weather_code is None for point in points)
    assert all(point.weather_data_status == "partial" for point in points)


def test_fallback_weather_points_do_not_use_sentinel(resolved_timezone, target_times):
    points = WeatherParser().build_fallback_points(target_times, resolved_timezone)

    assert len(points) == 96
    assert all(not point.raw_available for point in points)
    assert all(point.weather_data_status == "fallback" for point in points)
    assert "-999999" not in str([point.model_dump() for point in points])
