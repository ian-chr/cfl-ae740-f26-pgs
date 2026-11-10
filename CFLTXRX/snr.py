import struct
import datetime
from datetime import datetime
from socket import create_connection
from threading import Thread
import csv
import os

# Mapping of ports to team names
port_team_map = {
    11700: 'alpha',
    11701: 'bravo',
    11702: 'charlie',
    11703: 'delta',
    11704: 'echo'
}

def listen(port):
    try:
        team = port_team_map.get(port, "unknown")
        filename = f"snr/snr_{team}.csv"

        # Check if file exists; if not, create it and write the header
        if not os.path.isfile(filename):
            with open(filename, 'w', newline='') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(['timestamp', 'snr', 'cfo', 'sto', 'sfo'])

        while True:
            sock = create_connection(('127.0.0.1', port))

            while True:
                packet = sock.recv(4096)
                if not packet:
                    break
                
                snr, cfo, sto, sfo = struct.unpack('4f', packet[:16])
                timestamp = int(datetime.now().timestamp() * 1e3)  # from tcp.py
                #print(f"Received packet: {packet[:16].hex()}")
                #print(f"Received floats: {snr, cfo, sto, sfo} at {timestamp}")
                print(f"{datetime.now()} Team {team} SNR: {snr}")

                # Open CSV file in append mode and write the data
                with open(filename, 'a', newline='') as csvfile:
                    writer = csv.writer(csvfile)
                    writer.writerow([timestamp, snr, cfo, sto, sfo])

    except Exception as e:
        print(e)
        pass
        #_exit(1)

# Define the ports used for SNR data
ports = [11700, 11701, 11702, 11703, 11704]

# Create and start a thread for each port
threads = []
for port in ports:
    thread = Thread(target=listen, args=(port,))
    thread.start()
    threads.append(thread)

# Join all threads
for thread in threads:
    thread.join()
