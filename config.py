# config.py
import os

# Load secrets from .env next to this file; real environment variables win.
_env = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
if os.path.exists(_env):
    with open(_env, encoding="utf-8") as f:
        for line in f:
            key, sep, value = line.strip().partition("=")
            if sep and not key.startswith("#"):
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))
# Configuration for the Train Alert System

# Notification Settings
# Your unique ntfy.sh topic, set as NTFY_TOPIC in .env
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "")

# Schedule Settings
# Morning report is sent at REPORT_TIME; cancellations are monitored from then until END_TIME
REPORT_TIME = (6, 0)  # (Hour, Minute) 24h format
# Departure window of the trains to watch (e.g., 06:30 to 08:00)
START_TIME = (6, 30)  # (Hour, Minute) 24h format
END_TIME = (8, 0)      # (Hour, Minute) 24h format

# Logic Settings
# How often to check the status (in minutes)
CHECK_INTERVAL_MINS = 5
TEST_MODE = os.environ.get("TEST_MODE", "false").lower() in ("1", "true", "yes")

# Route Details
# We plan direct trips from 'Goes' to 'Rotterdam Centraal'
DEPARTURE_STATION = "Goes"
DESTINATION_STATION = "Rotterdam Centraal"

DEPARTURE_STATION_CODE = "GS"     # NS station code for Goes
DESTINATION_STATION_CODE = "RTD"  # NS station code for Rotterdam Centraal

# API Endpoints
# NS Reisinformatie trip planner (free key from https://apiportal.ns.nl, product "Ns-App")
NS_API_URL = "https://gateway.apiportal.ns.nl/reisinformatie-api/api/v3/trips"
NS_API_KEY = os.environ.get("NS_API_KEY", "")
