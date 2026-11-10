# Imports
from typing import List


# Constants
DAP_WRAPPER_LENGTH = 9 # DAP adds 9 bytes on top of data
DAP_FLAG = 0x01 # Your transmissions will be in the form of a RAP packet. This is the flag for a DAP, as seen in RAXRadioPacketFormat.pdf
LORA_DAP_SIZE = 226 # max number of bytes of the "data" field of DAP packets supported by current LoRa chip


# Function that splits a big bytearray into parts and wraps them with the DAP wrapper
def encode_dap(data: bytearray, max_size: int = 1012, PID: int = 0, file_number: int = 0) -> List[bytearray]:

    # Ensure that max_size is less than 1013
    if max_size >= 1013:
        raise ValueError("max_size must be less than 1013")

    # Split the original bytearray into a list of parts of size max_size
    parts = [data[i:i + max_size] for i in range(0, len(data), max_size)]
    total_parts = len(parts)

    # List for storing DAP parts
    dap_parts = []

    # Wrap each part with DAP
    for i, part in enumerate(parts):

        # Calculate the length of this DAP part
        part_length = DAP_WRAPPER_LENGTH + len(part) 
        
        # Encode fields
        PID_bytes = PID.to_bytes(1, 'little', signed=False)
        part_length_bytes = part_length.to_bytes(2, 'little', signed=False)
        file_number_bytes = file_number.to_bytes(2, 'little', signed=False)
        file_part_bytes = i.to_bytes(2, 'little', signed=False)
        total_parts_bytes = total_parts.to_bytes(2, 'little', signed=False)

        # Combine fields
        dap_part = PID_bytes + part_length_bytes + file_number_bytes + file_part_bytes + total_parts_bytes + part
        dap_parts.append(dap_part)

    return dap_parts


# Function that decodes a single DAP packet
def decode_dap(dap: bytearray) -> tuple[int, int, int, int, int, bytearray]:
    pid = dap[0]
    length      = int.from_bytes(dap[1:3], byteorder="little", signed=False)
    file_num    = int.from_bytes(dap[3:5], byteorder="little", signed=False)
    file_part   = int.from_bytes(dap[5:7], byteorder="little", signed=False)
    total_parts = int.from_bytes(dap[7:9], byteorder="little", signed=False)
    dap_data = dap[9:]
    return pid, length, file_num, file_part, total_parts, dap_data


# Function that checks if the DAP file has all parts
def validate_dap_file(file_name: str) -> List[int]:
    present_parts = []  # List of part numbers present in this file
    total_parts = None

    with open(file_name, 'r') as file:
        lines = file.readlines()  # Read all lines in the file

    for i, line in enumerate(lines):
        line = line.strip()  # Remove any trailing newline characters
        dap = bytes.fromhex(line)  # Convert the hex string back to binary

        if i == 0:
            # From the first line, extract the total number of parts
            _, _, _, file_part, total_parts, _ = decode_dap(dap)
            present_parts.append(file_part)
        else:
            # Extract file_part from subsequent lines
            _, _, _, file_part, _, _ = decode_dap(dap)
            present_parts.append(file_part)

    # Find missing parts
    missing_parts = [part for part in range(total_parts) if part not in present_parts]

    return missing_parts  # Return the list of missing parts


# Function that combines DAP parts into a single bytearray (does NOT include DAP wrapper bytes)
def combine_dap_parts(file_name: str) -> bytearray:
    combined_data = bytearray()
    parts = []

    with open(file_name, 'r') as file:
        lines = file.readlines()  # Read all lines in the file

    # Read each part and store it in a list along with its part number
    for line in lines:
        line = line.strip()  # Remove any trailing newline characters
        dap = bytes.fromhex(line)  # Convert the hex string back to binary
        
        # Decode the dap to extract the part number and the data
        _, _, _, file_part, _, dap_data = decode_dap(dap)
        
        # Store each part in a tuple (part_number, data)
        parts.append((file_part, dap_data))

    # Sort the parts by their part number
    parts.sort(key=lambda x: x[0])  # Sort by file_part (first element of tuple)

    # Combine the sorted parts into a single bytearray
    for _, dap_data in parts:
        combined_data.extend(dap_data)

    return combined_data


# Function that recreates a file based on combined DAP data
def save_file_from_dap(combined_dap_data: bytearray, file_name: str):

    # Save the file data to the new file
    with open(file_name, 'wb') as data_file:
        data_file.write(combined_dap_data)

    print(f"File saved as {file_name}")