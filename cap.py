# cap.py
# Command Application Packet (CAP) encoder/decoder for the RAP protocol

from typing import Tuple
from encode import checksum

CAP_FLAG = 0x02
ACK_FLAG = 0x05


def encode_cap(
    pid: int,
    ref_num: int,
    ex_time: int,
    cmd: int,
    args: bytearray
) -> bytearray:
    """
    Encodes a Command Application Packet (CAP).

    Args:
        pid (int): Primary ID (1 byte)
        ref_num (int): Command reference number (2 bytes)
        ex_time (int): Execution time in UNIX seconds (4 bytes)
        cmd (int): Command name (2 bytes)
        args (bytearray): Command-specific arguments, raw bytes

    Returns:
        bytearray: Encoded CAP packet ready for transmission
    """

    # Convert fixed fields to little-endian bytes
    pid_bytes = pid.to_bytes(1, "little")
    ref_bytes = ref_num.to_bytes(2, "little")
    time_bytes = ex_time.to_bytes(4, "little")
    cmd_bytes = cmd.to_bytes(2, "little")

    # Compute total length (header + args + checksum)
    total_length = 1 + 2 + 2 + 4 + 2 + len(args) + 2
    length_bytes = total_length.to_bytes(2, "little")

    # Construct packet before checksum
    data = bytearray(pid_bytes + length_bytes + ref_bytes + time_bytes + cmd_bytes + args)

    # Compute Fletcher-16 checksum
    check = bytes(checksum(data))

    # Append checksum
    cap_packet = data + check

    return cap_packet


def decode_cap(cap: bytearray) -> Tuple[int, int, int, int, int, bytearray]:
    """
    Decodes a Command Application Packet (CAP).

    Args:
        cap (bytearray): Raw CAP packet

    Returns:
        Tuple[int, int, int, int, int, bytearray]:
            (pid, length, ref_num, ex_time, cmd, args)

    Raises:
        RuntimeError: If checksum validation fails
    """

    pid = cap[0]
    length = int.from_bytes(cap[1:3], "little")
    ref_num = int.from_bytes(cap[3:5], "little")
    ex_time = int.from_bytes(cap[5:9], "little")
    cmd = int.from_bytes(cap[9:11], "little")

    # Arguments: from byte 11 to (length - 2)
    arg_end = length - 2
    args = cap[11:arg_end]

    # Checksum verification
    data_checksum = cap[arg_end:length]
    calc_checksum = bytes(checksum(cap[:arg_end]))

    if calc_checksum != data_checksum:
        raise RuntimeError(
            f"CAP checksum failed: expected {data_checksum.hex()}, calculated {calc_checksum.hex()}"
        )

    return pid, length, ref_num, ex_time, cmd, args


def encode_ack(pid: int, cmd: int, ref_num: int) -> bytearray:
    """
    Encodes an Acknowledgment (ACK) packet.

    Args:
        pid (int): Primary ID (1 byte)
        cmd (int): Command name (2 bytes)
        ref_num (int): Command reference number (2 bytes)

    Returns:
        bytearray: 5-byte ACK packet
    """
    pid_bytes = pid.to_bytes(1, "little")
    cmd_bytes = cmd.to_bytes(2, "little")
    ref_bytes = ref_num.to_bytes(2, "little")

    return bytearray(pid_bytes + cmd_bytes + ref_bytes)


def decode_ack(ack: bytearray) -> Tuple[int, int, int]:
    """
    Decodes an Acknowledgment (ACK) packet.

    Args:
        ack (bytearray): 5-byte ACK packet

    Returns:
        Tuple[int, int, int]: (pid, cmd, ref_num)

    Raises:
        ValueError: If the ACK packet is not exactly 5 bytes long
    """
    if len(ack) != 5:
        raise ValueError(f"ACK packet must be 5 bytes long, got {len(ack)} bytes")

    pid = ack[0]
    cmd = int.from_bytes(ack[1:3], "little")
    ref_num = int.from_bytes(ack[3:5], "little")

    return pid, cmd, ref_num


# Example usage
if __name__ == "__main__":

    # Example CAP encoding and decoding
    pid = 0x01   # FCPU subsystem
    ref_num = 0  # counter of how many commands we have sent
    ex_time = 0  # execute immediately
    cmd = 1      # DOWNLOAD_DAP_FILES

    file_name = "test_file.jpeg"
    file_parts = "ALL"
    file_parts = "0,6,7,42"
    args = bytearray(f"{file_name},{file_parts}".encode("utf-8"))
    
    cap_pkt = encode_cap(pid, ref_num, ex_time, cmd, args)
    print("Encoded CAP:", cap_pkt.hex())

    decoded_cap = decode_cap(cap_pkt)
    print("Decoded CAP:", decoded_cap)

    # Example ACK encoding and decoding
    ack_pkt = encode_ack(decoded_cap[0], decoded_cap[4], decoded_cap[2])
    print("Encoded ACK:", ack_pkt.hex())

    decoded_ack = decode_ack(ack_pkt)
    print("Decoded ACK:", decoded_ack)