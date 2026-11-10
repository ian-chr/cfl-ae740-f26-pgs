"""Shared config loader for pgs_ops (stdlib only, Python 3.8+)."""
import configparser
import os

HERE = os.path.dirname(os.path.abspath(__file__))
INI = os.environ.get("PGS_INI", os.path.join(HERE, "pgs.ini"))


def _expand(p):
    return os.path.expanduser(p)


def load():
    cp = configparser.ConfigParser(interpolation=None)
    if not cp.read(INI):
        raise SystemExit(f"config not found: {INI}")
    return cp


def paths(cp):
    p = {k: _expand(v) for k, v in cp["paths"].items()}
    p["pgs_ops"] = HERE
    return p


def teams(cp):
    """-> list of (team, packet_port, snr_port)"""
    b = cp["beacon"]
    names = [t.strip() for t in b["teams"].split(",") if t.strip()]
    pb, sb = int(b["packet_base_port"]), int(b["snr_base_port"])
    return [(n, pb + i, sb + i) for i, n in enumerate(names)]


def load_secrets(path=None):
    """Read secrets.env (KEY=VALUE) into a dict; real env vars win."""
    out = {}
    path = path or os.path.join(HERE, "secrets.env")
    if os.path.isfile(path):
        for line in open(path):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip("'\"")
    for k in ("MIDAS_TOKEN",):
        if k in os.environ:
            out[k] = os.environ[k]
    return out
