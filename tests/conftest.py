from __future__ import annotations

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from pv_forecast.config import load_config
from pv_forecast.services.weather_ingestion_service import FixtureWeatherProvider, WeatherParser
from pv_forecast.utils.time_utils import (
    ceil_to_next_interval,
    generate_target_times,
    resolve_timezone,
)


@pytest.fixture
def app_config():
    return load_config(Path("config/site.example.yaml"))


@pytest.fixture
def resolved_timezone(app_config):
    return resolve_timezone(
        app_config.site.timezone,
        app_config.site.latitude,
        app_config.site.longitude,
    )


@pytest.fixture
def issue_time(resolved_timezone):
    return datetime(2026, 1, 15, 5, 3, tzinfo=ZoneInfo(resolved_timezone))


@pytest.fixture
def target_times(app_config, issue_time):
    forecast_start = ceil_to_next_interval(issue_time, app_config.forecast.interval_minutes)
    return generate_target_times(
        forecast_start,
        app_config.forecast.point_count,
        app_config.forecast.interval_minutes,
    )


@pytest.fixture
def fixture_payload(target_times):
    return FixtureWeatherProvider().get_weather_payload(target_times)


@pytest.fixture
def weather_points(app_config, resolved_timezone, issue_time, fixture_payload):
    forecast_start = ceil_to_next_interval(issue_time, app_config.forecast.interval_minutes)
    return WeatherParser().parse(
        fixture_payload,
        forecast_start,
        app_config.forecast.point_count,
        resolved_timezone,
        "fixture",
    )
