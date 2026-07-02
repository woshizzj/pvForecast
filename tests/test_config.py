from pv_forecast.config import load_config


def test_load_site_example_config():
    config = load_config("config/site.example.yaml")

    assert config.site.site_id == "1"
    assert config.site.latitude == -35.0847036
    assert config.site.longitude == 138.5910657
    assert config.forecast.interval_minutes == 15
    assert config.forecast.point_count == 96
