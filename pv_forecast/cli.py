"""Command-line interface for dry-run phases."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

from pv_forecast.algorithms.clearsky import ClearSkyCalculator
from pv_forecast.clients.open_meteo_client import OpenMeteoClient
from pv_forecast.config import load_config
from pv_forecast.exceptions import PhaseNotImplementedError, PVForecastError, WeatherParsingError
from pv_forecast.logging_config import configure_logging
from pv_forecast.services.dry_run_reporter import build_run_summary, format_dry_run_report
from pv_forecast.services.pv_forecast_service import PVForecastService
from pv_forecast.services.weather_ingestion_service import FixtureWeatherProvider, WeatherParser
from pv_forecast.utils.time_utils import (
    ceil_to_next_interval,
    generate_target_times,
    resolve_timezone,
)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""

    parser = build_parser()
    args = parser.parse_args(argv)
    configure_logging(args.log_level)

    try:
        if args.command == "run":
            return run_command(args)
    except PVForecastError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    parser.print_help()
    return 1


def build_parser() -> argparse.ArgumentParser:
    """Build argument parser."""

    parser = argparse.ArgumentParser(prog="python -m pv_forecast")
    subparsers = parser.add_subparsers(dest="command")

    run_parser = subparsers.add_parser("run", help="Run PV forecast")
    run_parser.add_argument("--config", required=True, help="Path to YAML config")
    run_parser.add_argument("--dry-run", action="store_true", help="Print summary without writes")
    run_parser.add_argument(
        "--live-weather",
        action="store_true",
        help="Use real Open-Meteo weather in dry-run mode",
    )
    run_parser.add_argument("--log-level", default="INFO", help="Logging level")
    return parser


def run_command(args: argparse.Namespace) -> int:
    """Run fixture or live-weather dry-run."""

    if not args.dry_run:
        msg = "Phase 2B real write is not implemented in Phase 2A; use --dry-run"
        raise PhaseNotImplementedError(msg)

    config = load_config(args.config)
    resolved_timezone = resolve_timezone(
        config.site.timezone,
        config.site.latitude,
        config.site.longitude,
    )
    zone = ZoneInfo(resolved_timezone)
    issue_time = datetime.now(tz=zone)
    forecast_start = ceil_to_next_interval(issue_time, config.forecast.interval_minutes)
    target_times = generate_target_times(
        forecast_start,
        config.forecast.point_count,
        config.forecast.interval_minutes,
    )
    forecast_end = forecast_start + (
        target_times[-1] - target_times[0]
    ) + (target_times[1] - target_times[0])

    weather_parser = WeatherParser()
    weather_provider_name = "fixture"
    requested_weather_point_count: int | None = config.forecast.point_count
    returned_weather_fields: list[str] = []

    if args.live_weather:
        client = OpenMeteoClient(config.open_meteo)
        fetch_result = client.fetch_forecast(
            config.site,
            config.forecast,
            resolved_timezone,
            forecast_start,
        )
        weather_provider_name = config.open_meteo.provider
        requested_weather_point_count = fetch_result.request_point_count
        returned_weather_fields = fetch_result.returned_fields
        if fetch_result.success and fetch_result.payload is not None:
            try:
                weather_points = weather_parser.parse(
                    fetch_result.payload,
                    forecast_start,
                    config.forecast.point_count,
                    resolved_timezone,
                    weather_provider_name,
                )
            except WeatherParsingError:
                weather_points = weather_parser.build_fallback_points(
                    target_times,
                    resolved_timezone,
                    provider=weather_provider_name,
                    fallback_reason="open_meteo_parsing_failed",
                )
        else:
            weather_points = weather_parser.build_fallback_points(
                target_times,
                resolved_timezone,
                provider=weather_provider_name,
                fallback_reason=fetch_result.fallback_reason or "open_meteo_request_failed",
            )
    else:
        # Build params in dry-run to validate request shape without performing HTTP.
        OpenMeteoClient(config.open_meteo).build_request_params(
            config.site,
            config.forecast,
            resolved_timezone,
        )
        weather_provider = FixtureWeatherProvider()
        weather_payload = weather_provider.get_weather_payload(target_times)
        weather_provider_name = weather_provider.provider_name
        minutely = weather_payload.get("minutely_15")
        if isinstance(minutely, dict):
            returned_weather_fields = sorted(
                field_name for field_name in minutely if field_name != "time"
            )
        weather_points = weather_parser.parse(
            weather_payload,
            forecast_start,
            config.forecast.point_count,
            resolved_timezone,
            weather_provider_name,
        )

    forecast_start = weather_points[0].target_time
    forecast_end = forecast_start + (
        weather_points[-1].target_time - weather_points[0].target_time
    ) + (weather_points[1].target_time - weather_points[0].target_time)
    clear_sky_points = ClearSkyCalculator().calculate(
        config.site,
        [point.target_time for point in weather_points],
        resolved_timezone,
    )
    forecast_points = PVForecastService().generate_forecast(
        config.site,
        config.forecast,
        issue_time,
        weather_points,
        clear_sky_points,
    )
    summary = build_run_summary(
        site_id=config.site.site_id,
        resolved_timezone=resolved_timezone,
        issue_time=issue_time,
        forecast_start=forecast_start,
        forecast_end=forecast_end,
        forecast_points=forecast_points,
        weather_provider=weather_provider_name,
        requested_weather_point_count=requested_weather_point_count,
        returned_weather_fields=returned_weather_fields,
    )
    print(format_dry_run_report(summary, forecast_points))
    return 0
