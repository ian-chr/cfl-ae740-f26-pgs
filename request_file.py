# EXAMPLE USAGE:
# python request_file.py charlie test_image.jpeg


# Imports
import os
import sys
import cap
import dap
import time
import busio
import board
import logging
import argparse
import adafruit_rfm9x
from decode import decode_rap
from encode import encode_rap
from datetime import datetime
from digitalio import DigitalInOut, Direction, Pull

# Function to parse command line arguments
def parse_args():
    parser = argparse.ArgumentParser(description='Set team name and file name.')
    parser.add_argument('team', type=str, help='Name of the team (e.g., tango)')
    parser.add_argument('file_name', type=str, help='Name of the file (e.g., test_image.jpeg)')
    return parser.parse_args()

# Timeout (in seconds) (X seconds since last DAP)
TIMEOUT = 20
LORA_MAX_PAYLOAD = 252 # LoRa can only send packets 252 bytes long

# CAP constants
PID = 0x01        # FCPU subsystem
EX_TIME = 0       # execute immediately
CMD = 1           # DOWNLOAD_DAP_FILES

# Folders
DAP_FOLDER = "DAPs/"
IMG_FOLDER = "Images/"
LOG_FOLDER = "Logs/"

# Ensure required directories exist
for folder in [DAP_FOLDER, IMG_FOLDER, LOG_FOLDER]:
    if not os.path.exists(folder):
        os.makedirs(folder)

# Dictionary to map team names to LoRa frequencies
teams_frequencies = {
    "alpha": 436.950,
    "bravo": 437.075,
    "charlie": 437.2,
    "delta": 437.325,
    "echo": 437.450
}

# Function that updates a file name to avoid overwriting existing files
def get_incremented_filename(filepath):
    if not os.path.exists(filepath):
        return filepath
    
    # Split the filepath into base and extensions
    parts = filepath.split('.')
    base = parts[0]
    extensions = parts[1:]
    
    i = 1
    new_filepath = f"{base}-{i}.{'.'.join(extensions)}"
    while os.path.exists(new_filepath):
        i += 1
        new_filepath = f"{base}-{i}.{'.'.join(extensions)}"
    
    return new_filepath


def main():

    REF_NUM = 0  # counter of how many commands we have sent

    script_start_time = time.time()

    args = parse_args()
    
    team = args.team
    file_name = args.file_name

    if team not in teams_frequencies:
        print(f"Error: Team '{team}' is not recognized.")
        return

    frequency = teams_frequencies[team]

    # Generate a timestamped log filename
    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    log_filename = os.path.join(LOG_FOLDER, f'log_{timestamp}.log')

    # Configure logging
    logging.basicConfig(
        filename=log_filename,
        filemode='a',
        level=logging.DEBUG,
        format='%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # LoRa setup
    CS = DigitalInOut(board.CE1) # init CS pin for SPI
    RESET = DigitalInOut(board.D25) # init RESET pin for the RFM9x module
    spi = busio.SPI(board.SCK, MOSI=board.MOSI, MISO=board.MISO) # init SPI
    rfm9x = adafruit_rfm9x.RFM9x(spi, CS, RESET, frequency) # init object for the radio
    rfm9x.tx_power = 23 # TX power in dBm (23 dBm = 0.2 W)

    # Auxiliary variables
    file_received = False # flag that shows if all parts were received
    first_request = True  # flag that shows if we're making an intital request that asks for ALL parts
    missing_parts = [] # list for storing missing parts
    packet_count = 0 # counter of received DAP packets

    logging.debug("Entering main loop...")
    logging.debug(f"Team: {team}, frequency: {frequency}, file name: {file_name}")

    dap_file_name = None

    # Main loop
    while not file_received:
        
        # Send command
        ack_flag = False
        while not ack_flag:
            if first_request:
                file_parts = "ALL"
                args = bytearray(f"{file_name},{file_parts}".encode("utf-8"))
                cap_pkt = cap.encode_cap(PID, REF_NUM, EX_TIME, CMD, args)
                rap_pkt = encode_rap(cap.CAP_FLAG, cap_pkt)
                rfm9x.send(rap_pkt)
                REF_NUM += 1
                print(f'Sent CAP+RAP packet: {file_name}, parts={file_parts}')
                logging.debug(f'Sent CAP+RAP packet: {file_name}, parts={file_parts}')

            if not first_request:
                # Incrementally build the list of missing parts, ensuring we don't exceed LoRa payload limit
                selected_parts = []
                for num in missing_parts:
                    # Tentatively add the next part
                    temp_parts = selected_parts + [num]
                    file_parts = ",".join(str(n) for n in temp_parts)
                    args = bytearray(f"{file_name},{file_parts}".encode("utf-8"))
                    cap_pkt = cap.encode_cap(PID, REF_NUM, EX_TIME, CMD, args)
                    rap_pkt = encode_rap(cap.CAP_FLAG, cap_pkt)

                    # Check encoded packet size
                    if len(rap_pkt) > LORA_MAX_PAYLOAD:
                        # Stop before exceeding the limit
                        break
                    else:
                        # Accept this part and continue building
                        selected_parts.append(num)

                # Construct and send the final valid packet
                file_parts = ",".join(str(n) for n in selected_parts)
                args = bytearray(f"{file_name},{file_parts}".encode("utf-8"))
                cap_pkt = cap.encode_cap(PID, REF_NUM, EX_TIME, CMD, args)
                rap_pkt = encode_rap(cap.CAP_FLAG, cap_pkt)
                rfm9x.send(rap_pkt)
                REF_NUM += 1
                print(f"Sent CAP+RAP packet for missing parts: {file_parts}")
                logging.debug(f"Sent CAP+RAP packet for missing parts: {file_parts}")

            # Receive ACK
            packet = None
            packet = rfm9x.receive(timeout=2)

            if packet is not None:
                prev_packet = packet
                rssi = rfm9x.last_rssi
                snr = rfm9x.last_snr

                logging.debug(f'Received packet ({len(prev_packet)} bytes): {prev_packet.hex()}, RSSI: {rssi}, SNR: {snr}')

                # Try decoding as RAP
                try:
                    rap, rap_data, pid, sid, rap_type = decode_rap(packet)
                    if rap_type == cap.ACK_FLAG:
                        ack_flag = True
                        pid, cmd, ref_num = cap.decode_ack(rap_data)
                        print(f'Received ACK, pid: {pid}, cmd: {cmd}, ref_num: {ref_num}')
                        logging.debug(f'Received ACK, pid: {pid}, cmd: {cmd}, ref_num: {ref_num}')
                except Exception as e:
                    logging.error(f"Failed to parse RAP packet: {e}")

        # Receive DAPs
        # Start timer
        last_packet_time = time.time()

        # Receive packets
        prev_packet = None
        while True:
            packet = None
            packet = rfm9x.receive()

            #print("PACKET RECEIVED:")
            #print(packet)

            # Check if the timeout has been reached (X second since the last DAP)
            if time.time() - last_packet_time >= TIMEOUT:
                logging.debug('Timeout reached, exiting loop.')
                print("\nTimeout reached, exiting loop.")
                print()
                break

            if packet is not None:
                prev_packet = packet
                rssi = rfm9x.last_rssi
                snr = rfm9x.last_snr

                logging.debug(f'Received packet ({len(prev_packet)} bytes): {prev_packet.hex()}, RSSI: {rssi}, SNR: {snr}')

                # If this is a RAP packet
                if prev_packet[0] == 0xAB and prev_packet[1] == 0xCD:

                    # Decode RAP
                    rap, rap_data, pid, sid, rap_type = decode_rap(prev_packet) # from manage.py

                    # If this is a DAP packet
                    if rap_type == dap.DAP_FLAG:
                        packet_count += 1

                        # Reset the last_packet_time timer
                        last_packet_time = time.time()

                        logging.debug(f'Received DAP, DAP count: {packet_count}, RSSI: {rssi}, SNR: {snr}')

                        # If this is the first DAP packet we have received (not necessarily part number 1)
                        if packet_count == 1:
                            # Decode the DAP packet
                            pid, length, file_num, file_part, total_parts, dap_data = dap.decode_dap(rap_data)
                            print(f"First packet: pid={pid}, length={length}, file_num={file_num}, file_part={file_part}, total_parts={total_parts}")
                            logging.debug(f"First packet: pid={pid}, length={length}, file_num={file_num}, file_part={file_part}, total_parts={total_parts}")
                            
                            # Create a file to store the DAP packets
                            dap_file_name = f'{DAP_FOLDER}DAP_{file_name}.txt'
                            dap_file_name = get_incremented_filename(dap_file_name)

                            with open(dap_file_name, 'w') as file:
                                file.write(rap_data.hex() + '\n')

                            # Set the first_request flag to False
                            first_request = False

                        # If this is not the first DAP packet
                        else:
                            # Append data to file
                            with open(dap_file_name, 'a') as file:
                                file.write(rap_data.hex() + '\n')

                        print(f'\rPacket count: {packet_count}', end='', flush=True)

        # Validate the DAP file (get a list of missing parts)
        if dap_file_name is not None:
            missing_parts = dap.validate_dap_file(dap_file_name)
            valid = True if not missing_parts else False
            if not valid:
                print(f"Missing {len(missing_parts)} parts: {missing_parts}")
                logging.debug(f"Missing {len(missing_parts)} parts: {missing_parts}")
                continue
            if valid:
                print("All parts are present")
                logging.debug("All parts are present")
                file_received = True
        else:
            logging.error("No DAPs received")
            sys.exit("Exiting: No DAPs received")

    print('FILE RECEIVED')
    logging.debug('FILE RECEIVED')

    # Read the DAP file and combine all parts into a single byte array
    combined_dap_data = dap.combine_dap_parts(dap_file_name)
    print(f"File size: {len(combined_dap_data)} bytes")
    logging.debug(f"File size: {len(combined_dap_data)} bytes")

    # Create the final file name
    final_file_name = dap_file_name.replace('.txt', '').replace('DAP_', '').replace(DAP_FOLDER, IMG_FOLDER)

    # Recreate the file and save it in the original format
    dap.save_file_from_dap(combined_dap_data, final_file_name)


    script_end_time = time.time()
    execution_time = script_end_time - script_start_time
    print(f"Execution time: {execution_time:.2f} seconds")
    logging.debug(f"Execution time: {execution_time:.2f} seconds")

if __name__ == '__main__':
    main()
