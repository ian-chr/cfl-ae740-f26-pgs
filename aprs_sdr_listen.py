# aprs_sdr_listen.py
import sys
import datetime

import aprslib
import pymap3d as pm

import config

print("Ready to decode (SDR)…")

observer_lat = config.OBSERVER_LAT
observer_lon = config.OBSERVER_LON
observer_alt = config.OBSERVER_ALT
track_callsigns = config.TRACK_CALLSIGNS

AZEL_FILE = config.AZEL_FILE
APRS_LOG_FILE = config.APRS_LOG_FILE


def write_azel_and_log(source, decoded, az, el, rng):
    """
    Write az/el to azel.txt and a detailed line to aprs_log.txt.
    Uses a single write per line to avoid interleaving when multiple
    processes append concurrently.
    """
    timestamp = datetime.datetime.now()

    # azel.txt: preserve float strings, no rounding (the geodetic2aer output)
    line_azel = f"{timestamp}, {az}, {el}\n"
    with open(AZEL_FILE, "a") as f:
        f.write(line_azel)

    # aprs_log.txt: include source (SDR / APRS-IS)
    line_log = (
        f"{timestamp}; "
        f"source={source}; "
        f"{decoded}; "
        f"POINTING AT:{az}, {el}; "
        f"RANGE: {rng} m\n"
    )
    with open(APRS_LOG_FILE, "a") as j:
        j.write(line_log)


while True:
    # multimon-ng outputs lines like: "APRS: ...rawpacket..."
    raw = sys.stdin.readline()
    if not raw:
        break

    packet = raw.replace("APRS: ", "").strip()
    if not packet:
        continue

    print(packet)
    try:
        decoded = aprslib.parse(packet)
        print(datetime.datetime.now())
        print(decoded)

        src = decoded.get("from")
        print(src)

        if src in track_callsigns:
            lat = decoded.get("latitude")
            lon = decoded.get("longitude")
            alt = decoded.get("altitude")

            if lat is None or lon is None:
                print("Packet has no location info, skipping.")
                continue

            print(f"APRS AT: {lat}, {lon}, {alt}")

            az, el, rng = pm.geodetic2aer(
                lat, lon, alt,
                observer_lat, observer_lon, observer_alt
            )

            print(f"POINTING AT: {az}, {el}")

            # Clamp elevation (preserve behavior, but clamp only before writing)
            if el < config.EL_MIN:
                el = config.EL_MIN
            if el > config.EL_MAX:
                el = config.EL_MAX

            print(f"RANGE: {rng} m")

            write_azel_and_log("SDR", decoded, az, el, rng)

    except Exception as e:
        print("Error in SDR packet processing:", e)
        # swallow and continue, as in the original code
        continue
