"""Constants for the Pool Filter Backflush integration."""

import logging
from datetime import timedelta

DOMAIN = "pool_filter"
LOGGER = logging.getLogger(__package__)

DEFAULT_HOST = "192.168.8.19"

# The controller is a single-threaded ESP8266, so poll gently when idle and
# only speed up while a backflush is running.
IDLE_INTERVAL = timedelta(seconds=10)
ACTIVE_INTERVAL = timedelta(seconds=2)
LOG_INTERVAL = timedelta(hours=1)
