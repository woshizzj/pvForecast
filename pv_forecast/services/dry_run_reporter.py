"""Dry-run output formatting."""

from __future__ import annotations

from pv_forecast.models.forecast import ForecastPoint, RunSummary


def build_run_summary(
    site_id: str,
    resolved_timezone: str,
    issue_time,
    forecast_start,
    forecast_end,
    forecast_points: list[ForecastPoint],
    weather_provider: str,
    requested_weather_point_count: int | None = None,
    returned_weather_fields: list[str] | None = None,
) -> RunSummary:
    """Build dry-run summary."""

    forecast_modes = {point.forecast_mode for point in forecast_points}
    forecast_mode = next(iter(forecast_modes)) if len(forecast_modes) == 1 else "mixed"
    fallback_reasons = {point.fallback_reason for point in forecast_points if point.fallback_reason}
    weather_statuses = {point.weather_data_status for point in forecast_points}
    weather_data_status = next(iter(weather_statuses)) if len(weather_statuses) == 1 else "mixed"
    returned_fields = returned_weather_fields or []
    field_degradation_used = weather_data_status in {"partial", "mixed"} or any(
        point.weather_factor_source
        not in {
            "global_tilted_irradiance_instant",
            "global_tilted_irradiance",
        }
        for point in forecast_points
        if point.solar_elevation > 0
    )
    return RunSummary(
        site_id=site_id,
        resolved_timezone=resolved_timezone,
        issue_time=issue_time,
        forecast_start=forecast_start,
        forecast_end=forecast_end,
        point_count=len(forecast_points),
        max_forecast_power_kw=max(point.forecast_power_kw for point in forecast_points),
        total_forecast_energy_kwh=sum(point.forecast_energy_kwh for point in forecast_points),
        weather_provider=weather_provider,
        forecast_mode=forecast_mode,
        requested_weather_point_count=requested_weather_point_count,
        returned_weather_fields=returned_fields,
        weather_data_status=weather_data_status,
        field_degradation_used=field_degradation_used,
        fallback_reason=", ".join(sorted(fallback_reasons)) if fallback_reasons else None,
    )


def format_dry_run_report(summary: RunSummary, forecast_points: list[ForecastPoint]) -> str:
    """Format human-readable dry-run report."""

    lines = [
        "PV Forecast Dry Run",
        f"site_id: {summary.site_id}",
        f"resolved_timezone: {summary.resolved_timezone}",
        f"issue_time: {summary.issue_time.isoformat()}",
        f"forecast_start: {summary.forecast_start.isoformat()}",
        f"forecast_end: {summary.forecast_end.isoformat()}",
        f"point_count: {summary.point_count}",
        f"max_forecast_power_kw: {summary.max_forecast_power_kw:.3f}",
        f"total_forecast_energy_kwh: {summary.total_forecast_energy_kwh:.3f}",
        f"weather_provider: {summary.weather_provider}",
        f"forecast_mode: {summary.forecast_mode}",
        f"weather_data_status: {summary.weather_data_status}",
        f"field_degradation_used: {str(summary.field_degradation_used).lower()}",
    ]
    if summary.requested_weather_point_count is not None:
        lines.append(f"requested_weather_point_count: {summary.requested_weather_point_count}")
    if summary.returned_weather_fields:
        lines.append(f"returned_weather_fields: {', '.join(summary.returned_weather_fields)}")
    if summary.fallback_reason:
        lines.append(f"fallback_reason: {summary.fallback_reason}")

    lines.append("")
    lines.append("first_points:")
    lines.extend(_format_points(forecast_points[:3]))
    lines.append("")
    lines.append("last_points:")
    lines.extend(_format_points(forecast_points[-3:]))
    return "\n".join(lines)


def _format_points(points: list[ForecastPoint]) -> list[str]:
    return [
        (
            f"  - target_index={point.target_index} "
            f"target_time={point.target_time_iso} "
            f"power_kw={point.forecast_power_kw:.3f} "
            f"energy_kwh={point.forecast_energy_kwh:.3f} "
            f"confidence={point.confidence_score:.2f}"
        )
        for point in points
    ]
