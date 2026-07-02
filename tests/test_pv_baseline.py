from pv_forecast.algorithms.clearsky import ClearSkyCalculator


def test_clear_sky_baseline_generates_points(app_config, resolved_timezone, target_times):
    points = ClearSkyCalculator().calculate(app_config.site, target_times, resolved_timezone)

    assert len(points) == 96
    assert any(point.clear_sky_poa_wm2 > 0 for point in points)
    assert any(point.solar_elevation <= 0 for point in points)
