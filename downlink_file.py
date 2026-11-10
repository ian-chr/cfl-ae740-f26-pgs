# Imports
import os
import cap
import dap
import time
import busio
import board
import adafruit_rfm9x
from encode import encode_rap
from decode import decode_rap
from digitalio import DigitalInOut, Direction, Pull

# FCPU command codes (“Command Name” field in CAP)
DOWNLOAD_DAP_FILES = 0x01

# LoRa setup
CS = DigitalInOut(board.CE1) # init CS pin for SPI
RESET = DigitalInOut(board.D25) # init RESET pin for the RFM9x module
spi = busio.SPI(board.SCK, MOSI=board.MOSI, MISO=board.MISO) # init SPI
rfm9x = adafruit_rfm9x.RFM9x(spi, CS, RESET, 437.2) # init object for the radio

# LoRa settings
rfm9x.tx_power = 23                 # TX power in dBm (23 dBm = 0.2 W) (TODO, default 13)
# rfm9x.signal_bandwidth = 62500    # High bandwidth => high data rate and low range (TODO, default 12500)
# rfm9x.coding_rate = 5               # Coding rate (TODO, default 5)
# rfm9x.spreading_factor = 12         # Spreading factor (TODO, default 7)
# rfm9x.enable_crc = True           # crc (TODO, default True)


def handle_incoming_packet(packet):
    time.sleep(0.1)

    try:
        # Decode RAP (extract inner CAP)
        rap, rap_data, pid, sid, rap_type = decode_rap(packet)

        # Process only CAP commands
        if rap_type == cap.CAP_FLAG:
            # Decode the CAP packet
            pid, length, ref_num, ex_time, cmd, args = cap.decode_cap(rap_data)

            # Send ACK
            ack_cap = cap.encode_ack(pid, cmd, ref_num)
            ack_rap = encode_rap(cap.ACK_FLAG, ack_cap)
            rfm9x.send(ack_rap)
            print(f"Sent ACK for cmd={cmd}, ref={ref_num}")

            # Handle specific command types
            if cmd == DOWNLOAD_DAP_FILES:
                # Parse args: e.g. b"test_file.jpeg,ALL" or b"test_file.jpeg,0,6,7"
                args_decoded = args.decode("utf-8")
                parts = args_decoded.split(",")
                file_name = parts[0]
                file_parts_str = ",".join(parts[1:]) if len(parts) > 1 else ""

                if file_parts_str == "ALL" or file_parts_str == "":
                    print(f"[CMD] DOWNLOAD_DAP_FILES ALL for {file_name}")
                    downlink_dap(file_name, mode="ALL")
                else:
                    part_indices = [int(x) for x in file_parts_str.split(",")]
                    print(f"[CMD] DOWNLOAD_DAP_FILES PARTS={part_indices} for {file_name}")
                    downlink_dap(file_name, mode="PARTS", part_indices=part_indices)

            else:
                print(f"Unknown CAP command: {cmd}")

        else:
            # If not a CAP packet, ignore or handle differently (e.g., telemetry)
            print(f"Received non-CAP RAP packet, type={rap_type}")

    except Exception as e:
        print(f"Error decoding packet: {e}")


def downlink_dap(file_name, mode, part_indices=None):
    dap_file_name = f'dap_{file_name}_.txt'
    
    # Check if the dap file exists, if not, create it with the necessary parts
    if not os.path.exists(dap_file_name):
        try:
            with open(file_name, "rb") as original_file:
                original_data = original_file.read()

            #original_bytes = pickle.dumps(original_data)  # Huge byte array
            parts = dap.encode_dap(data=original_data, max_size=dap.LORA_DAP_SIZE-50, PID=0, file_number=0)
            print(f'len(parts)={len(parts)}')

            # Write each part to the new file as a new line
            with open(dap_file_name, 'w') as dap_file:  # Open in text mode
                for part in parts:
                    hex_part = part.hex()  # Convert binary data to hex string
                    dap_file.write(hex_part + '\n')  # Write hex string followed by newline

        except Exception as e:
            print(f"Error while creating dap file: {e}")
            return

    # Prepare a list to store requested DAP parts
    parts = []

    # If the whole file was requested
    if mode == "ALL":
        print(f"Handling all parts of file {file_name}")
        
        # Read all parts from the dap file
        try:
            with open(dap_file_name, 'r') as dap_file:
                for line in dap_file:
                    hex_part = line.strip()  # Read the hex string, remove newline
                    part = bytes.fromhex(hex_part)  # Convert hex string back to bytes
                    parts.append(part)
            print(f"Read {len(parts)} parts from {dap_file_name}")
        except Exception as e:
            print(f"Error while reading parts from dap file: {e}")

    # If only certain parts of the file were requested
    elif mode == "PARTS":
        print(f"Handling part indices {part_indices} of file {file_name}")
        
        # Read requested parts from the dap file
        try:
            with open(dap_file_name, 'r') as dap_file:
                for idx, line in enumerate(dap_file):
                    if idx in part_indices:
                        hex_part = line.strip()  # Read the hex string, remove newline
                        part = bytes.fromhex(hex_part)  # Convert hex string back to bytes
                        parts.append(part)
            print(f"Read {len(parts)} parts from {dap_file_name}")
        except Exception as e:
            print(f"Error while reading specific parts from dap file: {e}")
    else:
        print("Invalid mode")
        return

    # Downlink selected parts
    for part in parts:
        rap = encode_rap(dap.DAP_FLAG, part)
        #print(len(rap))
        rfm9x.send(rap)
        time.sleep(0.05)
        #break

    print('DAPs SENT')


prev_packet = None

while True:
    packet = rfm9x.receive()
    if packet is not None:
        prev_packet = packet
        print(f"Received packet ({len(packet)} bytes)")
        handle_incoming_packet(prev_packet)
