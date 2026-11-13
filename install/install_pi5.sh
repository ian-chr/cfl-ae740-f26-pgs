#!/usr/bin/env bash
# Pi 5 (beacon stack): Miniforge + conda env "gnuradio" (GNU Radio, UHD, gr-lora_sdr).
# Idempotent: safe to re-run. Needs internet and ~3 GB disk. Takes a while.
set -euo pipefail
CONDA_DIR="${CONDA_DIR:-$HOME/miniforge3}"
ENV_NAME="${ENV_NAME:-gnuradio}"

[ "$(uname -m)" = "aarch64" ] || { echo "Need 64-bit OS (uname -m = aarch64), got $(uname -m)"; exit 1; }

if [ ! -x "$CONDA_DIR/bin/conda" ]; then
  echo ">> Installing Miniforge to $CONDA_DIR"
  curl -fsSL -o /tmp/miniforge.sh \
    https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-aarch64.sh
  bash /tmp/miniforge.sh -b -p "$CONDA_DIR"
  rm -f /tmp/miniforge.sh
  "$CONDA_DIR/bin/conda" init bash >/dev/null
fi
CONDA="$CONDA_DIR/bin/conda"

if ! "$CONDA" env list | awk '{print $1}' | grep -qx "$ENV_NAME"; then
  echo ">> Creating env $ENV_NAME (GNU Radio 3.10 + UHD)"
  "$CONDA" create -y -n "$ENV_NAME" -c conda-forge gnuradio gnuradio-uhd numpy
fi

echo ">> Installing gr-lora_sdr (tapparelj channel)"
"$CONDA" install -y -n "$ENV_NAME" -c tapparelj -c conda-forge gnuradio-lora_sdr || \
  echo "!! conda install of gnuradio-lora_sdr failed -- build from source:
   https://github.com/tapparelj/gr-lora_sdr  (cmake, inside the '$ENV_NAME' env)"

echo ">> Fetching USRP firmware/FPGA images"
"$CONDA" run -n "$ENV_NAME" uhd_images_downloader || echo "!! uhd_images_downloader failed (retry later)"

echo ">> Verifying"
"$CONDA" run -n "$ENV_NAME" python -c "
from gnuradio import gr
import gnuradio.uhd, gnuradio.lora_sdr, numpy
print('OK: gnuradio', gr.version(), '+ uhd + lora_sdr')"
echo ">> USRP check (plug in the B205mini): $CONDA run -n $ENV_NAME uhd_find_devices"
echo "Set in pgs.ini [paths]:  conda = $CONDA"
