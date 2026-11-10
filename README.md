# yaesu-gs-2

Unified APRS/Yaesu Interface for PGS and FXB Ground Stations

---

## Overview

This repository provides a complete, unified software stack for tracking high-altitude balloons using APRS telemetry and driving Yaesu rotor controllers. It supports **two different ground station configurations**:

### **1. PGS (Portable Ground Station)**

* Has an SDR and captures APRS packets from RF.
* Also connects to APRS-IS for redundancy.
* Uses the **new Yaesu serial interface**.
* Runs: SDR listener + APRS-IS listener + balloon tracker.

### **2. FXB GS (Fixed Ground Station at FXB)**

* Does **not** have an SDR; relies solely on APRS-IS.
* Uses the **old Yaesu TCP socket interface**.
* Runs: APRS-IS listener + balloon tracker.

Behavior is controlled by a single variable inside `config.py`:

```python
GROUND_STATION = "PGS"   # or "FXB"
```

---

## System Architecture

The system is composed of three major components that work together:

### **1. APRS Data Ingestors**

Two independent scripts can supply position data:

* **SDR Listener (`aprs_sdr_listen.py`)**

  Receives RF APRS packets through an SDR using the pipeline:

  ```bash
  rtl_fm → multimon-ng → aprs_sdr_listen.py
  ```

  Only runs on PGS.

* **APRS-IS Listener (`aprs_tcp_listen.py`)**

  Connects to APRS-IS over the internet and receives packets matching the callsigns specified in `config.py`.
  Runs on both PGS and FXB.

Both listeners compute azimuth/elevation (az/el) from APRS GPS positions and write a line containing:

```
<timestamp>, <az>, <el>
```

into a shared file, `azel.txt`.
The writes are atomic, so concurrent writing is safe.

### **2. Shared Data File (`azel.txt`)**

This file is a simple append-only log of az/el commands. Both listeners contribute entries. The most recent entry always represents the best available balloon position.

### **3. Rotor Controller (`balloon_tracker.py`)**

This script continuously:

1. Reads the latest az/el from `azel.txt`.
2. Based on `GROUND_STATION` in `config.py`, selects one of two rotor interfaces:

   * **PGS:** new serial-based Yaesu interface.
   * **FXB:** old TCP-based Yaesu interface.
3. Sends commands to rotate the antennas.

---

## Configuration (`config.py`)

All settings are centralized in `config.py`:

* Ground station type (`PGS` or `FXB`).
* Observer latitude, longitude, altitude.
* Callsigns to track.
* APRS-IS connection info.
* Interface settings (serial or TCP).
* Timing parameters.

Example snippet:

```python
GROUND_STATION = "PGS"
TRACK_CALLSIGNS = ["KA8UGB-9"]
OBSERVER_LAT = 41.812699
OBSERVER_LON = -85.400252
OBSERVER_ALT = 292.2
```

---

## Running the System

Instructions differ depending on whether you're running PGS or FXB.

---

# **PGS (Portable Ground Station)**

### *Uses SDR + APRS-IS + new Yaesu interface*

### **1. Run the SDR Listener via the `radiocommand` script**

A dedicated file named `radiocommand` is included:

```bash
rtl_fm -f 144390000 -s 22050 - | multimon-ng -a AFSK1200 -A -t raw - | python3 aprs_sdr_listen.py
```

Make it executable:

```bash
chmod +x radiocommand
```

Run it:

```bash
./radiocommand
```

### **2. Run the APRS-IS Listener**

```bash
python3 aprs_tcp_listen.py
```

### **3. Run the Balloon Tracker**

```bash
python3 balloon_tracker.py
```

PGS will automatically use the **new Yaesu serial interface**.

### **Processes running on PGS:**

* `./radiocommand` (SDR → APRS)
* `aprs_tcp_listen.py` (APRS-IS)
* `balloon_tracker.py` (rotor control)

---

# **FXB GS (Fixed Ground Station)**

### *Uses APRS-IS only + old Yaesu TCP interface*

### **1. Set config.py to FXB mode**

```python
GROUND_STATION = "FXB"
```

### **2. Run APRS-IS Listener**

```bash
python3 aprs_tcp_listen.py
```

### **3. Run the Balloon Tracker**

```bash
python3 balloon_tracker.py
```

FXB will automatically use the **old TCP rotor interface**, sending commands like:

```
P <az> <el>
```

using the raw float strings from `azel.txt`.

### **Processes running on FXB:**

* `aprs_tcp_listen.py`
* `balloon_tracker.py`

---

## Output Files

### **azel.txt**

Append-only stream of az/el values computed from APRS packets. Used by the tracker.

### **aprs_log.txt**

Detailed log of all APRS packets, including az/el and ranges, with source labels.

---

## Troubleshooting / Testing

* If serial fails to open on PGS, the system automatically falls back to a FakeSerial object.
* If the FXB TCP rotor socket disconnects, the tracker automatically retries.
* Concurrent writing to `azel.txt` is safe due to atomic append writes on POSIX systems.