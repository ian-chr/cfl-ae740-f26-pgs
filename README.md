# LoRa_GNU_Radio

## How to Run (Headless Mode)

This setup allows the full LoRa receive + MIDAS ingest + SNR logging stack to run **entirely headless**. You can operate the system over SSH without any display environment or peripherals. The configuration also uses a **proxy script** to access `ixion.engin.umich.edu`, avoiding the need to run the U‑M VPN on the Raspberry Pi.

---

## 1st Terminal: Start the Headless GNU Radio Receiver

1. Activate the GNU Radio Conda environment:

   ```bash
   conda activate gnuradio
   ```
2. Navigate to the GNU Radio directory:

   ```bash
   cd lora_gnu_radio/GNU_radio/
   ```
3. Launch the headless LoRa receiver:

   ```bash
   python lora_RX_4_headless_light.py
   ```

This initializes the SDR flowgraph, demodulates incoming LoRa packets, and forwards decoded frames to the CFLTXRX layer.

---

## 2nd Terminal: Run the MIDAS Proxy Receiver

1. Navigate to the CFLTXRX directory:

   ```bash
   cd lora_gnu_radio/CFLTXRX/
   ```
2. Run the proxy-enabled MIDAS receive script:

   ```bash
   python CFL_MIDAS_RX_5_PORTS_PROXY.py
   ```

This process:

* Accepts decoded packets from the GNU Radio flowgraph.
* Uses a proxy to reach `ixion.engin.umich.edu` safely.
* Pushes telemetry and packet logs into the MIDAS backend.

No on-device VPN is required.

---

## 3rd Terminal: Run the SNR Logger

1. Navigate again to the CFLTXRX directory:

   ```bash
   cd lora_gnu_radio/CFLTXRX/
   ```
2. Start the SNR logging process:

   ```bash
   python snr.py
   ```

This records SNR measurements associated with each received packet.

---

## Output Locations

* **Packets** are saved in:

  ```
  lora_gnu_radio/CFLTXRX/packets/
  ```
* **SNR logs** are stored in:

  ```
  lora_gnu_radio/CFLTXRX/snr/
  ```