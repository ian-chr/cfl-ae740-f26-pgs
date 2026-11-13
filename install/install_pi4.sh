#!/usr/bin/env bash
# Pi 4 (tracking + uplink): apt tools (rtl_fm, multimon-ng) + Python venv "gs".
# Idempotent: safe to re-run.
set -euo pipefail
VENV="${VENV:-$HOME/gs}"

echo ">> apt packages"
sudo apt-get update
sudo apt-get install -y rtl-sdr multimon-ng python3-venv python3-pip build-essential

if [ ! -d "$VENV" ]; then
  echo ">> creating venv $VENV"
  python3 -m venv "$VENV"
fi
"$VENV/bin/pip" install --upgrade pip
echo ">> python deps (tracking: aprslib pymap3d pyserial; uplink: adafruit LoRa bonnet)"
"$VENV/bin/pip" install aprslib pymap3d pyserial \
    adafruit-blinka adafruit-circuitpython-rfm9x

echo ">> Verifying"
command -v rtl_fm && command -v multimon-ng
"$VENV/bin/python" -c "import aprslib, pymap3d, serial; print('OK: tracking deps')"
"$VENV/bin/python" -c "import board, busio, adafruit_rfm9x; print('OK: uplink deps')" || \
  echo "!! uplink deps need SPI enabled (sudo raspi-config -> Interfaces -> SPI) and a reboot"
echo ">> Unplug/replug the NESDR, then:  rtl_test -t"
echo "Use it with:  source $VENV/bin/activate"
