# aprs_tcp_listen.py
import datetime

import aprslib
import pymap3d as pm

import config

print("Ready to decode (APRS-IS)…")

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

    # azel.txt: preserve float strings, no rounding
    line_azel = f"{timestamp}, {az}, {el}\n"
    with open(AZEL_FILE, "a") as f:
        f.write(line_azel)

    line_log = (
        f"{timestamp}; "
        f"source={source}; "
        f"{decoded}; "
        f"POINTING AT:{az}, {el}; "
        f"RANGE: {rng} m\n"
    )
    with open(APRS_LOG_FILE, "a") as j:
        j.write(line_log)


def process_packet(packet):
    """Callback for aprslib.IS.consumer (packet is already a parsed dict)."""
    try:
        print(packet)

        decoded = packet
        print(datetime.datetime.now())
        print(decoded)

        src = decoded.get("from")
        print(src)

        if src not in track_callsigns:
            return

        lat = decoded.get("latitude")
        lon = decoded.get("longitude")
        alt = decoded.get("altitude")

        if lat is None or lon is None:
            print("Packet has no location info, skipping.")
            return

        print(f"APRS AT: {lat}, {lon}, {alt}")

        az, el, rng = pm.geodetic2aer(
            lat, lon, alt,
            observer_lat, observer_lon, observer_alt
        )

        print(f"POINTING AT: {az}, {el}")

        # Clamp elevation (preserve behavior, but clamp before writing)
        if el < config.EL_MIN:
            el = config.EL_MIN
        if el > config.EL_MAX:
            el = config.EL_MAX

        print(f"RANGE: {rng} m")

        write_azel_and_log("APRS-IS", decoded, az, el, rng)

    except Exception as e:
        print("Error in APRS-IS packet processing:", e)


# ----------------------------------------------------------
# APRS-IS connection + filtering
# ----------------------------------------------------------
filter_string = " ".join(f"b/{cs}" for cs in track_callsigns)

ais = aprslib.IS(
    config.APRSIS_USER,
    host=config.APRSIS_HOST,
    port=config.APRSIS_PORT,
)


print("Connecting to APRS-IS...")
ais.connect()

if filter_string.strip():
    print(f"Setting APRS-IS filter: {filter_string}")
    ais.set_filter(filter_string)
else:
    print("Warning: TRACK_CALLSIGNS is empty; filtering nothing!")

print("Listening to APRS-IS...\n")

# Start consuming packets
ais.consumer(callback=process_packet, immortal=True)
