"""Mac side: pull new beacons from the Pi spool and upload them to MIDAS.

    python midas_relay.py              # follow the Pi over ssh, upload as VPN allows
    python midas_relay.py --once       # drain whatever is pending, then exit
    python midas_relay.py --file F     # upload a copied beacons.jsonl (post-flight)

Safe to start/stop any time. Progress is a byte offset saved after every
successful upload, so nothing is skipped and (barring a crash between POST and
save) nothing is uploaded twice. If MIDAS/VPN is down it just keeps retrying;
the Pi keeps recording regardless.
"""
import argparse
import datetime
import json
import os
import subprocess
import sys
import time

import requests

import pgs_config


def read_new(source, offset):
    """Return bytes of the spool from `offset`, trimmed to whole lines."""
    if source["kind"] == "file":
        with open(source["path"], "rb") as f:
            f.seek(offset)
            chunk = f.read()
    else:
        cmd = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5",
               source["host"], f"tail -c +{offset + 1} {source['path']}"]
        r = subprocess.run(cmd, capture_output=True, timeout=30)
        if r.returncode != 0:
            raise OSError(r.stderr.decode(errors="replace").strip() or "ssh failed")
        chunk = r.stdout
    end = chunk.rfind(b"\n")
    return chunk[: end + 1] if end >= 0 else b""


def post(session, url, token, rec, verify):
    body = {
        "data": rec["hex"], "flag": rec["flag"], "pid": rec["pid"],
        "sid": rec["sid"], "received": True,
        "recorded_at": datetime.datetime.fromtimestamp(
            rec["ts"] / 1000.0, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f") + "Z",
    }
    return session.post(url, json=body, cookies={"_oauth2_proxy": token},
                        verify=verify, timeout=20)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--file", help="local beacons.jsonl instead of ssh")
    ap.add_argument("--dry-run", action="store_true", help="don't POST, just print")
    a = ap.parse_args()

    cp = pgs_config.load()
    rc, paths = cp["relay"], pgs_config.paths(cp)
    token = pgs_config.load_secrets().get("MIDAS_TOKEN", "")
    if not token and not a.dry_run:
        sys.exit("MIDAS_TOKEN missing: copy secrets.env.example to secrets.env")

    if a.file:
        source, tag = {"kind": "file", "path": os.path.expanduser(a.file)}, "file-" + os.path.basename(a.file)
    elif rc.get("pi_host", "").strip():
        source = {"kind": "ssh", "host": rc["pi_host"].strip(),
                  "path": os.path.join(paths["spool_dir"], "beacons.jsonl")}
        tag = rc["pi_host"].strip().replace("@", "_")
    else:
        source, tag = {"kind": "file", "path": os.path.join(paths["spool_dir"], "beacons.jsonl")}, "local"

    state_dir = os.path.expanduser(rc["state_dir"]); os.makedirs(state_dir, exist_ok=True)
    cursor_path = os.path.join(state_dir, f"cursor_{tag}.txt")
    rejected_path = os.path.join(state_dir, "rejected.jsonl")
    offset = int(open(cursor_path).read()) if os.path.isfile(cursor_path) else 0
    verify = rc.getboolean("verify_tls", fallback=True)
    poll = float(rc.get("poll_seconds", 2))

    session = requests.Session()
    sent = 0
    backoff = 1.0
    print(f"relay: {source}  cursor={offset}", flush=True)
    while True:
        try:
            chunk = read_new(source, offset)
        except (OSError, subprocess.TimeoutExpired) as e:
            print(f"[pi unreachable] {e}; retry in {poll}s", flush=True)
            if a.once: sys.exit(1)
            time.sleep(poll); continue

        stalled = False
        for raw in chunk.splitlines(keepends=True):
            try:
                rec = json.loads(raw)
            except ValueError:
                offset += len(raw); continue  # corrupt line: skip, don't wedge
            if a.dry_run:
                print("DRY", rec["seq"], rec["team"], rec["hex"][:24], flush=True)
            else:
                try:
                    r = post(session, rc["midas_url"], token, rec, verify)
                except requests.RequestException as e:
                    print(f"[midas unreachable] {type(e).__name__}; backing off {backoff:.0f}s "
                          f"(backlog grows on Pi, nothing lost)", flush=True)
                    stalled = True; break
                if r.status_code in (401, 403) or r.history:  # oauth2_proxy redirects to sign-in
                    print("[AUTH] MIDAS rejected token / not on VPN. Refresh secrets.env.", flush=True)
                    stalled = True; break
                if r.status_code >= 500:
                    print(f"[midas {r.status_code}] retrying", flush=True)
                    stalled = True; break
                if r.status_code >= 400:  # bad packet: park it, keep going
                    open(rejected_path, "a").write(raw.decode() if isinstance(raw, bytes) else raw)
                    print(f"[rejected {r.status_code}] seq={rec['seq']} -> {rejected_path}", flush=True)
            offset += len(raw); sent += 1
            open(cursor_path, "w").write(str(offset))
            if not a.dry_run:
                print(f"{datetime.datetime.now():%H:%M:%S} uploaded seq={rec['seq']} {rec['team']} (total {sent})", flush=True)
        if stalled:
            if a.once: sys.exit(2)
            time.sleep(backoff); backoff = min(backoff * 2, 30)
            continue
        backoff = 1.0
        if a.once:
            print(f"done: {sent} uploaded"); return
        time.sleep(poll)


if __name__ == "__main__":
    main()
