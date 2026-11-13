# pgs_ops — PGS launch-day tooling

Replaces the hand-built SOCKS5 proxy and the ~12-terminal launch with:
**record everything locally, upload when we can.**

```
 ┌──────────────── Pi 5 (pgs5) ────────────────┐
 │ GNU Radio ─tcp→ beacon_spool.py → beacons.jsonl │
 └─────────────────────────────────────┬────────┘
                                       │ ssh (tail -c from saved offset)
                  Mac (VPN on, U-M traffic only)
                  midas_relay.py ───────────────→ MIDAS
```

The Pi never talks to MIDAS. MIDAS/VPN/Starlink being down cannot lose or
delay a beacon; the backlog uploads when the Mac is connected, or after the flight.

## What runs where

| Machine | Command | Starts |
|---|---|---|
| Pi 5 (`pgs5`) | `python pgs.py beacon` | GNU Radio flowgraph, `beacon_spool.py`, `snr.py` |
| Pi 4 (`pgs4`) | `python pgs.py track` | `radiocommand` (SDR APRS), `aprs_tcp_listen.py`, `balloon_tracker.py` |
| FXB GS | `python pgs.py fxb` | `aprs_tcp_listen.py`, `balloon_tracker.py` |
| Mac | `.venv/bin/python pgs.py relay` | `midas_relay.py` |
| any | `python pgs.py status` | last beacon per team; last APRS packet + source |

Ctrl-C stops everything in that terminal; a crashed process restarts after 3 s.
Imaging (`uplink-gs/request_file.py`) is still manual.

## Installing dependencies (once per Pi)

```bash
./install/install_pi5.sh     # Pi 5: Miniforge, conda env "gnuradio" (GNU Radio, UHD, gr-lora_sdr), USRP images
./install/install_pi4.sh     # Pi 4: apt rtl-sdr + multimon-ng, venv ~/gs with aprslib/pymap3d/pyserial/adafruit
python pgs.py doctor beacon  # (or track / fxb / relay) -- verifies deps AND hardware before launch
```
Both scripts are idempotent. After the Pi 5 install set `conda = ~/miniforge3/bin/conda` in `pgs.ini`
(`pgs.py` runs commands through a non-login shell, so `conda` is not on PATH).
On the Pi 4 enable SPI (`raspi-config`) for the LoRa bonnet.

## One-time setup

**Every machine:** clone this repo, copy/edit its own `pgs.ini` (`[paths]` differ per machine).
Activate that machine's Python env first (`source gs/bin/activate` on Pi 4,
conda on FXB) — child processes inherit it.
Pull the updated `yaesu-gs-2` on Pi 4 and FXB (so `config.py` reads `pgs.ini`).

**Mac:**
```bash
cd pgs_ops
python3 -m venv .venv && .venv/bin/pip install requests
cp secrets.env.example secrets.env        # then paste MIDAS token (gitignored)
ssh-copy-id pi@<pi5-ip>                   # passwordless ssh is required
```
Add to `~/.ssh/config` so only the IP changes on launch day:
```
Host pgs5
    HostName 192.168.1.167     # re-check with: sudo nmap -sn 192.168.1.0/24
    User pi
Host pgs4
    HostName 192.168.1.235
    User pi
```

## Launch day

1. Power up, connect Mac to Starlink, `nmap` for Pi IPs, fix them in `~/.ssh/config`.
2. Mac: connect U-M VPN (**only U-M traffic**, so Starlink/SSH to the Pis stays local).
3. Edit `pgs.ini` on the Pi(s): observer position, callsigns, `aprs_freq_hz`.
4. Pi 5: `python pgs.py beacon`. Pi 4: `python pgs.py track`.
5. Mac: paste fresh MIDAS token into `secrets.env` (http://ixion.engin.umich.edu/user),
   then `.venv/bin/python pgs.py relay`.
6. Keep asking: *Are we tracking? When was the last APRS packet, and was it RF or internet?*
   (`python pgs.py status`; also aprs.fi, Grafana.)

## Post-flight

- If the relay never connected: copy `~/pgs_spool/beacons.jsonl` off the Pi 5, then
  `.venv/bin/python midas_relay.py --file beacons.jsonl`.
- Offload as before: `CFLTXRX/snr/`, `uplink-gs/Images/`, `uplink-gs/Logs/`,
  `yaesu-gs-2/aprs_log.txt`, and the spool. Check `~/.pgs_relay/rejected.jsonl` on the Mac.

## Relay behaviour

- Progress = byte offset saved after every successful upload; stop/restart any time.
- MIDAS unreachable or 5xx → exponential backoff (max 30 s), nothing skipped.
- Token expired / VPN off → loud `[AUTH]` message, keeps retrying.
- 4xx on one packet → parked in `rejected.jsonl`, queue continues.
- `--dry-run` prints without POSTing; `--once` drains and exits.
- Known gap: a crash between a successful POST and the cursor save can duplicate one packet.

## Lessons learned

### From F25 operations (Voloshin, Nov 2025)
**PGS**
1. APRS-IS performed well; the NESDR got almost nothing after burst.
2. NESDR should have listened on **144.35 MHz**, not 144.39 → now the `pgs.ini` default.
3. Solar was fine: 130 W in vs 80 W out, Bluetti ended at 98%.
4. RPi 5 can't stream I/Q *and* decode 5 teams (CPU-bound) → I/Q streaming descoped.
5. Bring more extension cords (one outlet short for the second laptop).

**FXB**
1. The FXB igate received packets very well.
2. FXB GS got no beacons; suspected cause: LNA removed for SHIELDS ops. Verify before flight.

### Software lessons behind this redesign
1. **Never put the network in the capture path.** The old uploader POSTed inside the receive
   loop with a 30 s timeout, so a dead proxy stalled reception and dropped beacons.
2. **U-M MFA needs a GUI, Tailscale is no longer allowed** → the only U-M-capable device is
   the operator's Mac, so the Mac pulls and uploads instead of acting as a proxy.
3. **Secrets don't belong in code.** The MIDAS cookie was committed in a script and expired
   every few weeks → `secrets.env`.
4. **One config file.** Coordinates, callsigns, frequency and IPs were spread over several
   scripts and hand-edited per launch.
5. **Fewer terminals = fewer mistakes.** The old checklist even listed two conflicting MIDAS
   scripts to run.
6. The old scripts also never wrote their `packets/*.csv` rows; the spool is now the record.
