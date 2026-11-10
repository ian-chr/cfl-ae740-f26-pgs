# balloon_tracker.py
import time
import datetime
import socket

import serial

import config


AZEL_FILE = config.AZEL_FILE


# ==========================================================
# Common helpers
# ==========================================================

def read_last_azel_line():
    """
    Read the last line from azel.txt and return the raw line and split fields.
    Returns (line_str, parts_list) or (None, None) on error/empty.
    """
    try:
        with open(AZEL_FILE, "r") as f:
            lines = f.read().strip().splitlines()
        if not lines:
            return None, None
        last = lines[-1]
        parts = last.split(",")
        if len(parts) < 3:
            return None, None
        return last, parts
    except Exception as e:
        print("Error reading AZEL_FILE:", e)
        return None, None


# ==========================================================
# PGS (new serial interface) implementation
# ==========================================================

class FakeSerial:
    """A dummy serial-like object for testing without hardware."""
    def write(self, data):
        print(f"[FAKE SERIAL] write: {data!r}")

    def flush(self):
        pass

    def readline(self):
        return b"[FAKE SERIAL RESPONSE]\n"

    def reset_input_buffer(self):
        pass

    def reset_output_buffer(self):
        pass


def open_serial(port, baudrate, timeout):
    try:
        ser = serial.Serial(port, baudrate, timeout=timeout)
        print(f"Opened serial port {port} at {baudrate} baud")
        time.sleep(2)
        ser.reset_input_buffer()
        ser.reset_output_buffer()
        return ser
    except serial.SerialException as e:
        print(f"[WARNING] Could not open {port}: {e}. Using FakeSerial instead.")
        return FakeSerial()


def format_angle(val, width=3, max_val=None):
    """
    Round float val to nearest int, clamp, and zero-pad.
    This is the behavior needed by the new Yaesu serial interface.
    """
    i = int(round(val))
    if max_val is not None:
        i = max(0, min(i, max_val))
    return f"{i:0{width}d}"


def send_command_serial(ser, cmd):
    """Write cmd (str) to serial, then read one line of response."""
    ser.write(cmd.encode("utf-8"))
    ser.flush()
    resp = ser.readline().decode("utf-8", errors="ignore").strip()
    return resp


def run_pgs():
    """Main loop for PGS GS using the new Yaesu serial interface."""
    ser = open_serial(
        config.PGS_SERIAL_PORT,
        config.PGS_BAUDRATE,
        config.PGS_SERIAL_TIMEOUT,
    )

    while True:
        _, parts = read_last_azel_line()
        if not parts:
            print("No valid data available in azel.txt; retrying…")
            time.sleep(config.PGS_LOOP_DELAY)
            continue

        # parts: [timestamp, az, el, ...]
        try:
            az = float(parts[1])
            el = float(parts[2])
        except ValueError:
            print("Could not parse az/el from azel.txt line; retrying…")
            time.sleep(config.PGS_LOOP_DELAY)
            continue

        print(f"[SOURCE] FILE | Az={az:.1f}°, El={el:.1f}°")

        # Format for Yaesu serial "Wxxx yyy\r"
        az_str = format_angle(az, max_val=360)
        el_str = format_angle(el, max_val=90)
        set_cmd = f"W{az_str} {el_str}\r"
        print("Sending:", set_cmd.strip())
        resp = send_command_serial(ser, set_cmd)
        if resp:
            print("Response:", resp)

        time.sleep(config.PGS_LOOP_DELAY)

        # Query current position
        current = send_command_serial(ser, "C2\r")
        print("Current position:", current)

        time.sleep(config.PGS_STATUS_DELAY)


# ==========================================================
# FXB GS (old TCP interface) implementation
# ==========================================================

def connect_fxb():
    """Connect to the FXB Yaesu controller over TCP, retrying on failure."""
    while True:
        try:
            client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client.connect((config.FXB_HOST, config.FXB_PORT))
            print("Connection to FXB rotor established")
            return client
        except Exception:
            print(
                f"Connection to FXB rotor failed, "
                f"trying again in {config.FXB_RECONNECT_DELAY}s"
            )
            time.sleep(config.FXB_RECONNECT_DELAY)


def run_fxb():
    """
    Main loop for FXB GS using the old TCP interface.

    PRESERVES EXACT OLD BEHAVIOR:
    - Reads last az/el from azel.txt
    - Uses the raw float strings from the file (no rounding)
    - Sends: "P <az> <el>"
    - Queries with "p"
    """
    client = connect_fxb()

    while True:
        _, azel_parts = read_last_azel_line()
        if not azel_parts:
            print("No valid data available in azel.txt; retrying…")
            time.sleep(config.FXB_LOOP_DELAY)
            continue

        # Exactly as in old script: use the raw string parts (float strings).
        az = azel_parts[1]  # may contain leading space
        el = azel_parts[2]  # may contain leading space

        # Send az/el command to rotor
        set_msg = "P " + str(az) + " " + str(el) + "\n"
        print("Sending to FXB rotor:", set_msg.strip())
        try:
            client.send(set_msg.encode("utf-8"))
        except Exception:
            print("FXB socket send failed; reconnecting…")
            client = connect_fxb()
            continue

        time.sleep(config.FXB_LOOP_DELAY)

        # Get rotor current az/el
        rcv_msg = "p" + "\n"
        try:
            client.send(rcv_msg.encode("utf-8"))
            recv = client.recv(1024)
            print("FXB rotor response:", recv.split(b"\n"))
        except Exception:
            print("FXB socket read failed; reconnecting…")
            client = connect_fxb()
            continue

        time.sleep(config.FXB_STATUS_DELAY)


# ==========================================================
# Entry point
# ==========================================================

if __name__ == "__main__":
    gs = config.GROUND_STATION.upper()
    print(f"balloon_tracker running in {gs} mode")

    if gs == "PGS":
        run_pgs()
    elif gs == "FXB":
        run_fxb()
    else:
        raise ValueError(f"Unsupported GROUND_STATION in config: {config.GROUND_STATION}")
