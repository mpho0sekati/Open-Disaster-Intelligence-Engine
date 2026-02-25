# Create a logger setup that:
# 1. Imports logging and pathlib
# 2. Reads log level and file path from config using get_config()
# 3. Creates logs directory if it doesn't exist
# 4. Sets up both console and file handlers
# 5. Uses format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
# 6. Provides get_logger(name: str) function that returns configured logger
# 7. Import get_config from odie.config
import logging
from pathlib import Path
from odie.config import get_config


_LOGGING_CONFIGURED = False


def setup_logging() -> None:
    """Configure logging based on config settings."""
    global _LOGGING_CONFIGURED
    if _LOGGING_CONFIGURED:
        return

    config = get_config()
    log_level = config.get("logging", {}).get("level", "INFO")
    log_file = config.get("logging", {}).get("file", "logs/odie.log")

    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    logging.basicConfig(
        level=getattr(logging, log_level, logging.INFO),
        format=log_format,
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(),
        ],
    )

    _LOGGING_CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """Get a configured logger instance."""
    setup_logging()
    return logging.getLogger(name)


if __name__ == "__main__":
    logger = get_logger(__name__)
    logger.info("Logger test successful!")