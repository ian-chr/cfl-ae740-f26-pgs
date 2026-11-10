# config.py
import os

# Values below can be overridden by env vars (PGS_*) set by pgs_ops/pgs.py,
# which reads them from pgs_ops/pgs.ini. Running scripts by hand still works.
"""
Global configuration for balloon tracking.

- Observer location
- Callsigns to track
- Ground station type (PGS or FXB)
- Interface settings (serial / TCP)
"""

# -----------------------------
# Ground station selection
# -----------------------------
# "PGS"  -> New Yaesu serial interface (on portable GS with SDR)
# "FXB"  -> Old Yaesu TCP interface (FXB GS, no SDR)
GROUND_STATION = os.environ.get("PGS_GROUND_STATION", "PGS")  # or "FXB"


# -----------------------------
# Observer location (station position)
# -----------------------------
# Replace these with your actual station coordinates
OBSERVER_LAT = float(os.environ.get("PGS_OBSERVER_LAT", 41.812699))
OBSERVER_LON = float(os.environ.get("PGS_OBSERVER_LON", -85.400252))
OBSERVER_ALT = float(os.environ.get("PGS_OBSERVER_ALT", 292.2))  # meters

# FXB GS location
# OBSERVER_LAT = 42.29345345673013
# OBSERVER_LON = -83.71207313437607
# OBSERVER_ALT = 290


# -----------------------------
# Callsigns to track (APRS)
# -----------------------------
# All listeners (SDR + APRS-IS) will track ALL of these callsigns.
TRACK_CALLSIGNS = [c.strip() for c in os.environ.get("PGS_TRACK_CALLSIGNS", "KA8UGB-9").split(",") if c.strip()]


# -----------------------------
# Shared file paths
# -----------------------------
AZEL_FILE = "azel.txt"
APRS_LOG_FILE = "aprs_log.txt"


# -----------------------------
# PGS (new Yaesu serial interface) settings
# -----------------------------
PGS_SERIAL_PORT = "/dev/ttyUSB0"
PGS_BAUDRATE = 9600
PGS_SERIAL_TIMEOUT = 1  # seconds

# Loop timing for PGS balloon_tracker
PGS_LOOP_DELAY = 2      # seconds between set commands
PGS_STATUS_DELAY = 1    # seconds between status queries


# -----------------------------
# FXB GS (old Yaesu TCP interface) settings
# -----------------------------
FXB_HOST = "192.168.10.21"  # TODO: adjust
FXB_PORT = 4533
FXB_RECONNECT_DELAY = 5     # seconds between reconnect attempts
FXB_LOOP_DELAY = 2          # seconds between set commands
FXB_STATUS_DELAY = 1        # seconds between status prints


# -----------------------------
# APRS-IS connection settings
# -----------------------------
APRSIS_HOST = "rotate.aprs2.net"
APRSIS_PORT = 14580
APRSIS_USER = "NOCALL"       # replace with your callsign
APRSIS_PASSCODE = "-"        # replace with your real passcode if needed


# -----------------------------
# Elevation clamping (both listeners)
# -----------------------------
EL_MIN = 0.0
EL_MAX = 50.0
