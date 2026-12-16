"""Constants for the Duplicacy Backup Monitor integration."""

from typing import Final

DOMAIN: Final = "duplicacy"

DEFAULT_URL: Final = "http://localhost:9750"
DEFAULT_SCAN_INTERVAL: Final = 30
MIN_SCAN_INTERVAL: Final = 10
MAX_SCAN_INTERVAL: Final = 3600

CONF_URL: Final = "url"
CONF_SCAN_INTERVAL: Final = "scan_interval"
