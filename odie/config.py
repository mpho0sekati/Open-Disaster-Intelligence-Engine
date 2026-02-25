# Create a config loader that:
# 1. Uses PyYAML to load config.yaml from parent directory
# 2. Provides a get_config() function that returns the config dict
# 3. Caches the config after first load (use global variable)
# 4. Raises FileNotFoundError if config.yaml doesn't exist
# 5. Use pathlib for file paths
import yaml
from pathlib import Path
from typing import Any, Dict, Optional

CONFIG_PATH = Path(__file__).parent.parent / "config.yaml"

_config: Optional[Dict[str, Any]] = None


def load_config() -> Dict[str, Any]:
    """Load configuration from YAML file."""
    global _config
    if _config is None:
        if not CONFIG_PATH.exists():
            raise FileNotFoundError(f"Config file not found: {CONFIG_PATH}")
        with CONFIG_PATH.open("r", encoding="utf-8") as f:
            _config = yaml.safe_load(f)
    return _config


def get_config() -> Dict[str, Any]:
    """Get loaded configuration."""
    return load_config()


if __name__ == "__main__":
    config = get_config()
    print(config)