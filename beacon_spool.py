"""Pi 5 side: GNU Radio TCP ports -> decode RAP -> local spool. No network, no MIDAS.

Replaces CFL_MIDAS_RX_5_PORTS*.py. Reuses decode.py from lora_gnu_radio/CFLTXRX
(found via [paths] lora_gnu_radio in pgs.ini).
"""
import datetime
import os
import socket
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pgs_config
from spool import Spool

_cp = pgs_config.load()
sys.path.insert(0, os.path.join(pgs_config.paths(_cp)["lora_gnu_radio"], "CFLTXRX"))
from decode import decode_rap  # noqa: E402  (lives in lora_gnu_radio/CFLTXRX)

SYNC = b"\xAB\xCD"
RADIOHEAD_HDR = 4  # Adafruit RadioHead header stripped by the old scripts too


def listen(team, port, spool):
    while True:
        try:
            sock = socket.create_connection(("127.0.0.1", port), timeout=10)
            sock.settimeout(None)
            print(f"[{team}] connected :{port}", flush=True)
            while True:
                data = sock.recv(4096)
                if not data:
                    break
                if SYNC not in data:
                    continue
                ts = int(time.time() * 1000)
                try:
                    pkt, rap, pid, sid, flag = decode_rap(data[RADIOHEAD_HDR:])
                    if rap is None:
                        continue
                    seq = spool.append(ts, team, pid, sid, flag, pkt.hex())
                    print(f"{datetime.datetime.now():%H:%M:%S} [{team}] seq={seq} "
                          f"sid={sid} {len(pkt)}B", flush=True)
                except Exception as e:  # never let one bad packet kill the thread
                    print(f"[{team}] decode error: {e!r}", flush=True)
        except (OSError, socket.timeout) as e:
            print(f"[{team}] port {port} unavailable ({e}); retrying", flush=True)
        time.sleep(2)


def main():
    cp = pgs_config.load()
    spool = Spool(pgs_config.paths(cp)["spool_dir"])
    print(f"spooling to {spool.path}", flush=True)
    for team, pport, _ in pgs_config.teams(cp):
        threading.Thread(target=listen, args=(team, pport, spool),
                         daemon=True).start()
    while True:
        time.sleep(3600)


if __name__ == "__main__":
    main()
