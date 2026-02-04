import os
import yaml

CONFIG_PATH = os.getenv("CONFIG_PATH", "config.yaml")


def load_config() -> dict:
    """Load configuration from YAML file."""
    with open(CONFIG_PATH, "r") as f:
        return yaml.safe_load(f)


def get_scoring_points() -> dict:
    """Get scoring point values."""
    config = load_config()
    return config.get("scoring", {}).get("points", {})


def get_scoring_thresholds() -> dict:
    """Get scoring thresholds."""
    config = load_config()
    return config.get("scoring", {}).get("thresholds", {})


def get_services() -> list:
    """Get service offerings."""
    config = load_config()
    return config.get("services", [])


def get_sourcer_locations() -> list:
    """Get configured locations for sourcing."""
    config = load_config()
    return config["schedule"]["sourcer"]["locations"]
