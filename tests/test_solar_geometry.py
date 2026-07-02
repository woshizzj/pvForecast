from pv_forecast.utils.solar_geometry import compass_to_open_meteo_azimuth


def test_compass_to_open_meteo_azimuth_examples():
    assert compass_to_open_meteo_azimuth(0) == -180
    assert compass_to_open_meteo_azimuth(90) == -90
    assert compass_to_open_meteo_azimuth(180) == 0
    assert compass_to_open_meteo_azimuth(270) == 90
