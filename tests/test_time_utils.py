from datetime import datetime
from zoneinfo import ZoneInfo

from pv_forecast.utils.time_utils import (
    ceil_to_next_interval,
    generate_target_times,
    resolve_timezone,
    utc_epoch_ms,
)


def test_timezone_auto_detects_adelaide(app_config):
    timezone_name = resolve_timezone(
        app_config.site.timezone,
        app_config.site.latitude,
        app_config.site.longitude,
    )

    assert timezone_name == "Australia/Adelaide"


def test_time_window_generates_96_quarter_hour_points(resolved_timezone):
    issue_time = datetime(2026, 1, 15, 5, 3, tzinfo=ZoneInfo(resolved_timezone))
    forecast_start = ceil_to_next_interval(issue_time, 15)
    target_times = generate_target_times(forecast_start, 96, 15)

    assert forecast_start.minute == 15
    assert len(target_times) == 96
    assert all(
        (target_times[index + 1] - target_times[index]).total_seconds() == 900
        for index in range(95)
    )
    assert isinstance(utc_epoch_ms(target_times[0]), int)
