"""Append-only JSONL spool. One line per beacon; the file is the source of truth.

Line: {"seq":int,"ts":ms,"team":str,"pid":int,"sid":int,"flag":int,"hex":str}
The uploader tracks a BYTE OFFSET into this file, so it never needs a database
and can resume from anywhere (ssh `tail -c`, or a copied file post-flight).
"""
import json
import os
import threading


class Spool:
    def __init__(self, spool_dir):
        os.makedirs(spool_dir, exist_ok=True)
        self.path = os.path.join(spool_dir, "beacons.jsonl")
        self._lock = threading.Lock()
        self._seq = 0
        if os.path.isfile(self.path):
            with open(self.path, "rb") as f:
                self._seq = sum(1 for _ in f)

    def append(self, ts, team, pid, sid, flag, hexdata):
        with self._lock:
            self._seq += 1
            rec = {"seq": self._seq, "ts": ts, "team": team, "pid": pid,
                   "sid": sid, "flag": flag, "hex": hexdata}
            line = (json.dumps(rec, separators=(",", ":")) + "\n").encode()
            # O_APPEND + one write() => whole line lands atomically
            fd = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
            try:
                os.write(fd, line)
                os.fsync(fd)
            finally:
                os.close(fd)
            return self._seq
