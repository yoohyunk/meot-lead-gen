import pytest
from src.config import load_config


def test_load_config_returns_schedule():
    config = load_config()
    assert "schedule" in config
    assert "sourcer" in config["schedule"]
    assert "scorer" in config["schedule"]


def test_load_config_has_locations():
    config = load_config()
    locations = config["schedule"]["sourcer"]["locations"]
    assert len(locations) > 0
    assert "location" in locations[0]
    assert "categories" in locations[0]
