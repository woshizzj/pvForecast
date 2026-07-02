from __future__ import annotations

import socket
import sys
from pathlib import Path

from pv_forecast.cli import main
from pv_forecast.clients.open_meteo_client import OpenMeteoClient, OpenMeteoFetchResult
from pv_forecast.services.weather_ingestion_service import FixtureWeatherProvider
from pv_forecast.utils.time_utils import generate_target_times


def test_cli_dry_run_outputs_summary_without_external_access(capsys, monkeypatch):
    original_path_open = Path.open

    def guarded_path_open(self, *args, **kwargs):
        if str(self).endswith("config/secrets/aliyun_tablestore_credentials.csv"):
            raise AssertionError("dry-run must not read real credential CSV")
        return original_path_open(self, *args, **kwargs)

    def forbidden_network(*args, **kwargs):
        raise AssertionError("dry-run must not access network")

    monkeypatch.setattr(Path, "open", guarded_path_open)
    monkeypatch.setattr(socket, "create_connection", forbidden_network)

    exit_code = main(["run", "--config", "config/site.example.yaml", "--dry-run"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "PV Forecast Dry Run" in captured.out
    assert "point_count: 96" in captured.out
    assert "weather_provider: fixture" in captured.out
    assert "first_points:" in captured.out
    assert "last_points:" in captured.out
    assert "tablestore" not in sys.modules


def test_cli_live_weather_dry_run_uses_mocked_fetch_without_storage_or_credentials(
    capsys, monkeypatch
):
    original_path_open = Path.open

    def guarded_path_open(self, *args, **kwargs):
        if str(self).endswith("config/secrets/aliyun_tablestore_credentials.csv"):
            raise AssertionError("live dry-run must not read real credential CSV")
        return original_path_open(self, *args, **kwargs)

    def forbidden_network(*args, **kwargs):
        raise AssertionError("unit tests must not access network")

    def fake_fetch(self, site, forecast, resolved_timezone, forecast_start):
        target_times = generate_target_times(
            forecast_start,
            forecast.point_count,
            forecast.interval_minutes,
        )
        payload = FixtureWeatherProvider().get_weather_payload(target_times)
        return OpenMeteoFetchResult(
            success=True,
            payload=payload,
            request_point_count=96,
            returned_fields=sorted(
                field_name
                for field_name in payload["minutely_15"]
                if field_name != "time"
            ),
            http_status=200,
        )

    monkeypatch.setattr(Path, "open", guarded_path_open)
    monkeypatch.setattr(socket, "create_connection", forbidden_network)
    monkeypatch.setattr(OpenMeteoClient, "fetch_forecast", fake_fetch)

    exit_code = main(
        [
            "run",
            "--config",
            "config/site.example.yaml",
            "--dry-run",
            "--live-weather",
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "weather_provider: open-meteo" in captured.out
    assert "requested_weather_point_count: 96" in captured.out
    assert "returned_weather_fields:" in captured.out
    assert "forecast_end: [" not in captured.out
    assert "tablestore" not in sys.modules


def test_cli_live_weather_failure_uses_clear_sky_fallback(capsys, monkeypatch):
    def fake_fetch(self, site, forecast, resolved_timezone, forecast_start):
        return OpenMeteoFetchResult(
            success=False,
            fallback_reason="open_meteo_request_failed",
            error_message="network unavailable",
        )

    monkeypatch.setattr(OpenMeteoClient, "fetch_forecast", fake_fetch)

    exit_code = main(
        [
            "run",
            "--config",
            "config/site.example.yaml",
            "--dry-run",
            "--live-weather",
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "forecast_mode: clear_sky_fallback" in captured.out
    assert "fallback_reason: open_meteo_request_failed" in captured.out


def test_cli_rejects_real_write_in_phase_1(capsys):
    exit_code = main(["run", "--config", "config/site.example.yaml"])

    captured = capsys.readouterr()
    assert exit_code == 2
    assert "Phase 2B real write is not implemented in Phase 2A" in captured.err
