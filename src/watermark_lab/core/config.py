"""Configuration management with hierarchy."""

import logging
import os
from importlib import resources
from pathlib import Path
from typing import Any, Dict

import yaml

logger = logging.getLogger(__name__)


def load_config() -> Dict[str, Any]:
    """
    Load configuration with hierarchy.
    
    Priority (highest to lowest):
    1. Environment variables (WATERMARK_LAB_*)
    2. Project config (./config.yaml)
    3. User config (~/.watermark_lab/config.yaml)
    4. Packaged defaults (resources/defaults.yaml)
    
    Returns:
        Configuration dictionary
    """
    config = {}
    
    # 1. Load packaged defaults
    try:
        defaults_text = resources.files("watermark_lab").joinpath(
            "resources/defaults.yaml"
        ).read_text(encoding="utf-8")
        config.update(yaml.safe_load(defaults_text))
        logger.debug("Loaded packaged defaults")
    except FileNotFoundError:
        logger.warning("Packaged defaults file not found")
    
    # 2. Load user config
    user_config_path = Path.home() / '.watermark_lab' / 'config.yaml'
    if user_config_path.exists():
        with open(user_config_path) as f:
            user_config = yaml.safe_load(f)
            if user_config:
                _deep_update(config, user_config)
        logger.debug(f"Loaded user config from {user_config_path}")
    
    # 3. Load project config
    project_config_path = Path('config.yaml')
    if project_config_path.exists():
        with open(project_config_path) as f:
            project_config = yaml.safe_load(f)
            if project_config:
                _deep_update(config, project_config)
        logger.debug(f"Loaded project config from {project_config_path}")
    
    # 4. Override with environment variables
    for key, value in os.environ.items():
        if key.startswith('WATERMARK_LAB_'):
            config_key = key[14:].lower()
            config[config_key] = value
            logger.debug(f"Override from env: {config_key}={value}")
    
    logger.info("Configuration loaded successfully")
    return config


def _deep_update(base: dict, update: dict) -> None:
    """
    Deep update dictionary (modifies base in-place).
    
    Args:
        base: Base dictionary to update
        update: Dictionary with updates
    """
    for key, value in update.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_update(base[key], value)
        else:
            base[key] = value


def get_config_value(config: dict, key_path: str, default: Any = None) -> Any:
    """
    Get configuration value using dot notation.
    
    Args:
        config: Configuration dictionary
        key_path: Dot-separated key path (e.g., 'embedding.default_alpha')
        default: Default value if key not found
        
    Returns:
        Configuration value or default
    """
    keys = key_path.split('.')
    value = config
    
    for key in keys:
        if isinstance(value, dict) and key in value:
            value = value[key]
        else:
            return default
    
    return value
