"""Configuration loading."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from pv_forecast.exceptions import ConfigError
from pv_forecast.models.site_config import AppConfig


def load_config(config_path: str | Path) -> AppConfig:
    """Load and validate YAML configuration."""

    path = Path(config_path)
    try:
        with path.open("r", encoding="utf-8") as file_obj:
            raw_config = yaml.safe_load(file_obj)
    except FileNotFoundError as exc:
        msg = f"Config file not found: {path}"
        raise ConfigError(msg) from exc
    except yaml.YAMLError as exc:
        msg = f"Config YAML parse failed: {path}"
        raise ConfigError(msg) from exc

    if raw_config is None:
        msg = f"Config file is empty: {path}"
        raise ConfigError(msg)

    try:
        return AppConfig.model_validate(raw_config)
    except ValidationError as exc:
        missing_or_invalid = "; ".join(
            ".".join(str(part) for part in error["loc"]) for error in exc.errors()
        )
        msg = f"Config validation failed: {missing_or_invalid}"
        raise ConfigError(msg) from exc
