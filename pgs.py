#!/usr/bin/env python3
"""One terminal per machine.

    python pgs.py beacon     # Pi 5: GNU Radio + spool + SNR, supervised
    python pgs.py track      # Pi 4: SDR APRS + APRS-IS + rotor
    python pgs.py fxb        # FXB GS
    python pgs.py relay      # Mac: pull from Pi, upload to MIDAS
    python pgs.py doctor X   # check deps/hardware for profile X before launch
    python pgs.py status     # health: last beacon per team, last APRS pkt + source
Ctrl-C stops everything. Crashed processes restart after 3 s.
"""
import os
import re
import signal
import subprocess
import sys
import threading
import time

import pgs_config


def station_env(cp):
    s = cp["station"]
    return {
        "PGS_GROUND_STATION": s["ground_station"], "PGS_OBSERVER_LAT": s["observer_lat"],
        "PGS_OBSERVER_LON": s["observer_lon"], "PGS_OBSERVER_ALT": s["observer_alt"],
        "PGS_TRACK_CALLSIGNS": s["track_callsigns"], "PGS_APRS_FREQ_HZ": s["aprs_freq_hz"],
        "PGS_INI": pgs_config.INI,
    }


def child_env(cp, paths):
    env = {**os.environ, **station_env(cp)}
    vb = os.path.join(paths.get("venv", ""), "bin")
    if paths.get("venv") and os.path.isdir(vb):
        env["PATH"] = vb + os.pathsep + env.get("PATH", "")
        env["VIRTUAL_ENV"] = paths["venv"]
    return env


def parse_line(v, paths):
    m = re.match(r"\s*cwd=(.*?)\s*;\s*cmd=(.*)", v, re.S)
    if not m:
        sys.exit(f"bad profile line (want 'cwd=... ; cmd=...'): {v}")
    fmt = lambda x: os.path.expanduser(x.strip().format(**paths))
    return fmt(m.group(1)), fmt(m.group(2))


def supervise(name, cwd, cmd, env, stop):
    while not stop.is_set():
        p = subprocess.Popen(cmd, shell=True, cwd=cwd, env=env, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, start_new_session=True)
        def pump():
            for line in p.stdout:
                print(f"[{name:7}] {line.rstrip()}", flush=True)
        t = threading.Thread(target=pump, daemon=True); t.start()
        while p.poll() is None and not stop.is_set():
            time.sleep(0.5)
        if stop.is_set():
            try: os.killpg(p.pid, signal.SIGTERM)
            except ProcessLookupError: pass
            return
        print(f"[{name:7}] exited {p.returncode}; restarting in 3s", flush=True)
        time.sleep(3)


def run_profile(profile):
    cp = pgs_config.load()
    sec = f"profile:{profile}"
    if sec not in cp:
        sys.exit(f"no [{sec}] in pgs.ini")
    paths = pgs_config.paths(cp)
    env = child_env(cp, paths)
    stop = threading.Event()
    ths = []
    for name, v in cp[sec].items():
        cwd, cmd = parse_line(v, paths)
        th = threading.Thread(target=supervise, args=(name, cwd, cmd, env, stop))
        th.start(); ths.append(th)
    try:
        while any(t.is_alive() for t in ths): time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nstopping...", flush=True); stop.set()
        for t in ths: t.join()


CHECKS = {  # profile -> [(label, shell test)]
    "beacon": [
        ("conda", "{conda} --version"),
        ("gnuradio+uhd+lora_sdr", "{conda} run -n gnuradio python -c 'import gnuradio.uhd, gnuradio.lora_sdr'"),
        ("USRP visible", "{conda} run -n gnuradio uhd_find_devices | grep -q Serial"),
        ("decode.py", "test -f {lora_gnu_radio}/CFLTXRX/decode.py"),
    ],
    "track": [
        ("rtl_fm", "command -v rtl_fm"), ("multimon-ng", "command -v multimon-ng"),
        ("aprslib/pymap3d/serial", "python3 -c 'import aprslib, pymap3d, serial'"),
        ("RTL-SDR dongle", "rtl_test -t 2>&1 | grep -q 'Found 1\\|Found [1-9]'"),
        ("yaesu-gs-2", "test -f {yaesu_gs}/config.py"),
    ],
    "relay": [("requests", "python3 -c 'import requests'"), ("secrets.env", "test -f {pgs_ops}/secrets.env")],
}
CHECKS["fxb"] = CHECKS["track"][2:]


def doctor(profile):
    cp = pgs_config.load(); paths = pgs_config.paths(cp)
    bad = 0
    for label, test in CHECKS.get(profile, []):
        ok = subprocess.run(test.format(**paths), shell=True, env=child_env(cp, paths), stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL).returncode == 0
        bad += not ok
        print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    print("ready" if not bad else f"{bad} problem(s): see install/install_pi5.sh or install_pi4.sh")
    return bad


def status():
    cp = pgs_config.load(); paths = pgs_config.paths(cp)
    now = time.time()
    # beacons
    import json
    sp = os.path.join(paths["spool_dir"], "beacons.jsonl")
    last = {}
    if os.path.isfile(sp):
        for line in open(sp):
            try: r = json.loads(line); last[r["team"]] = r
            except ValueError: pass
    print("BEACONS (spool)")
    for team, _, _ in pgs_config.teams(cp):
        r = last.get(team)
        print(f"  {team:8} " + (f"last {now - r['ts']/1000:6.0f}s ago  seq={r['seq']}" if r else "none yet"))
    # APRS
    lg = os.path.join(paths["yaesu_gs"], "aprs_log.txt")
    print("APRS")
    if os.path.isfile(lg):
        tail = open(lg).read().strip().splitlines()[-1:]
        if tail:
            m = re.search(r"source=([^;]+)", tail[0])
            print(f"  last pkt via {m.group(1) if m else '?'}: {tail[0][:19]}")
        else: print("  no packets yet")
    else:
        print("  no aprs_log.txt")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "status": status()
    elif cmd == "doctor": sys.exit(doctor(sys.argv[2] if len(sys.argv) > 2 else sys.exit("usage: pgs.py doctor beacon|track|fxb|relay")))
    elif cmd == "relay": os.execvp(sys.executable, [sys.executable, os.path.join(pgs_config.HERE, "midas_relay.py")] + sys.argv[2:])
    elif cmd: run_profile(cmd)
    else: print(__doc__)
