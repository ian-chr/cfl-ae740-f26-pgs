# Uplink-GS: Satellite File Downlink Protocol

This repository provides an example implementation of a ground station (GS) client and a satellite (flight software) server for downloading files from a satellite. The core of this repository is the communication protocol designed for robustness over an unreliable radio link (like LoRa).

This document serves as an Interface Control Document (ICD) for the communication protocol. A satellite software developer should be able to use this document to implement flight software compatible with the provided ground station client.

## Repository Structure

-   `request_file.py`: The ground station client application. It sends requests to the satellite to download a specific file.
-   `downlink_file.py`: An example flight software (FSW) application that runs on the satellite. It listens for file requests, processes them, and sends the file back in pieces.
-   `cap.py`: Defines the **Command Application Protocol (CAP)**.
-   `dap.py`: Defines the **Data Application Protocol (DAP)**.
-   `encode.py` / `decode.py`: These modules handle the **Radio Application Protocol (RAP)**, which is the outermost packet layer.
-   `test_image.jpeg`: An example file for testing the downlink process.

## Communication Protocol

The communication protocol is a three-layered system designed for transferring files over a simple radio link. The layers are:

1.  **RAP (Radio Application Protocol):** The outermost framing layer.
2.  **CAP (Command Application Protocol):** For sending commands.
3.  **DAP (Data Application Protocol):** For fragmenting and transmitting file data.

A typical exchange involves the GS sending a `CAP` packet (wrapped in `RAP`) to the FSW, and the FSW responding with an `ACK` packet and then a stream of `DAP` packets (each wrapped in `RAP`).

### 1. RAP (Radio Application Protocol)

RAP is the outermost layer that encapsulates all data transmitted over the radio. Its primary purpose is to identify the type of data being sent (e.g., a command or a file part).

A RAP packet has the following structure:

| Field      | Size (bytes) | Description                                                                                             |
| :--------- | :----------- | :------------------------------------------------------------------------------------------------------ |
| Sync Word  | 2            | `0xABCD` to identify the start of a packet.                                                             |
| RAP Type   | 1            | Defines the type of the encapsulated packet. See table below.                                           |
| Data       | Variable     | The payload (e.g., a full CAP, DAP, or ACK packet).                                                     |
| Checksum   | 2            | A 16-bit checksum for integrity verification (implementation specific, e.g., Fletcher-16).              |

**RAP Types:**

| Type ID | Constant     | Description                               |
| :------ | :----------- | :---------------------------------------- |
| `0x01`  | `DAP_FLAG`   | Payload is a DAP packet (file data).      |
| `0x02`  | `CAP_FLAG`   | Payload is a CAP packet (command).        |
| `0x05`  | `ACK_FLAG`   | Payload is an ACK packet.                 |

### 2. CAP (Command Application Protocol)

CAP is used by the Ground Station to send commands to the satellite. The satellite uses an `ACK` packet (see below) to acknowledge receipt of a command.

#### CAP Command Packet

Sent from GS to FSW.

| Field     | Size (bytes) | Endianness | Description                                                                                                                            |
| :-------- | :----------- | :--------- | :------------------------------------------------------------------------------------------------------------------------------------- |
| PID       | 1            | -          | Primary ID (e.g., `0x01` for the FCPU subsystem).                                                                                        |
| Length    | 2            | Little     | Total length of the CAP packet (header + args + checksum).                                                                             |
| Ref Num   | 2            | Little     | A reference number for the command, incremented by the GS for each new command. Used to match ACKs to commands.                          |
| Ex Time   | 4            | Little     | Execution time in UNIX seconds. `0` for immediate execution.                                                                           |
| Command   | 2            | Little     | The command ID. For file download, this is `1` (`DOWNLOAD_DAP_FILES`).                                                                 |
| Arguments | Variable     | -          | Command-specific arguments. For `DOWNLOAD_DAP_FILES`, this is a UTF-8 encoded string like `"filename.jpg,ALL"` or `"filename.jpg,0,1,5"`. |
| Checksum  | 2            | -          | Fletcher-16 checksum of the packet content before this field.                                                                          |

#### ACK (Acknowledgment) Packet

Sent from FSW to GS to confirm a command was received. This is a distinct packet type, not a variation of CAP.

| Field   | Size (bytes) | Endianness | Description                                           |
| :------ | :----------- | :--------- | :---------------------------------------------------- |
| PID     | 1            | -          | Primary ID of the acknowledging subsystem.            |
| Command | 2            | Little     | The command ID that is being acknowledged.            |
| Ref Num | 2            | Little     | The reference number of the command being acknowledged. |

### 3. DAP (Data Application Protocol)

DAP is used by the satellite's FSW to send file data to the GS. A file is broken down into multiple DAP packets, each containing a chunk of the file.

| Field       | Size (bytes) | Endianness | Description                                                              |
| :---------- | :----------- | :--------- | :----------------------------------------------------------------------- |
| PID         | 1            | -          | Primary ID (e.g., `0x01` for the FCPU subsystem).                          |
| Length      | 2            | Little     | Total length of this DAP packet.                                         |
| File Number | 2            | Little     | An ID for the file being transferred.                                    |
| File Part   | 2            | Little     | The 0-indexed number of this specific file part/chunk.                   |
| Total Parts | 2            | Little     | The total number of parts the file has been split into.                  |
| Data        | Variable     | -          | The actual chunk of file data. The max size depends on the radio's MTU.  |

## File Downlink Sequence

The process of downloading a file is as follows:

1.  **Initial Request (GS -> FSW):**
    *   The GS constructs a `CAP` command packet with `Command = 1` (DOWNLOAD\_DAP\_FILES).
    *   The `Arguments` field is set to `"{file_name},ALL"`.
    *   The `CAP` packet is wrapped in a `RAP` packet (`RAP Type = 0x02`) and transmitted.

2.  **Acknowledgment (FSW -> GS):**
    *   The FSW receives the `RAP` packet, unwraps it, and decodes the `CAP` command.
    *   The FSW immediately sends back an `ACK` packet to confirm receipt. The ACK contains the `PID`, `Command`, and `Ref Num` from the original request.
    *   The `ACK` packet is wrapped in a `RAP` packet (`RAP Type = 0x05`) for transmission.

3.  **File Preparation (FSW):**
    *   The FSW reads the requested file from its filesystem.
    *   It splits the file into smaller chunks.
    *   It generates a `DAP` packet for each chunk. The `File Part` and `Total Parts` fields are populated accordingly.

4.  **Data Transmission (FSW -> GS):**
    *   The FSW sends the `DAP` packets one by one.
    *   Each `DAP` packet is wrapped in a `RAP` packet (`RAP Type = 0x01`) and transmitted. A small delay between packets is recommended.

5.  **Data Reception & Validation (GS):**
    *   The GS receives the stream of `DAP` packets. It has a timeout that triggers if no packet is received for a certain duration (e.g., 10 seconds).
    *   After the transmission stream stops (or times out), the GS inspects the `File Part` number of all received `DAP` packets to identify any missing parts.

6.  **Re-requesting Missing Parts (GS -> FSW):**
    *   If parts are missing, the GS sends a new `CAP` command.
    *   This time, the `Arguments` field contains a comma-separated list of the missing part numbers, e.g., `"{file_name},5,12,23"`.
    *   The process repeats from step 2, but the FSW will only send the specifically requested `DAP` packets.

7.  **File Reassembly (GS):**
    *   Once the GS has received all parts, it sorts them in the correct order using the `File Part` number.
    *   It concatenates the `Data` from each `DAP` packet to reconstruct the original file.

This sequence ensures that the entire file can be transferred reliably, even if some packets are lost during transmission.

## Usage

To run the ground station client and request a file:

```bash
python request_file.py <team_name> <file_name_on_satellite>
```

-   `<team_name>`: Determines the LoRa frequency to use (e.g., `victor`). The mapping is defined in `request_file.py`.
-   `<file_name_on_satellite>`: The name of the file you want to download from the satellite's filesystem (e.g., `test_image.jpeg`).

**Example:**

```bash
python request_file.py victor test_image.jpeg
```

The client will log its progress and save the received file parts and the final reconstructed file in local folders (`DAPs/`, `Images/`, `Logs/`).