import time
import requests
import datetime
import csv
import os
from os import _exit
from datetime import datetime
from decode import decode_rap
from socket import create_connection
from threading import Thread

# Mapping of ports to team names
port_team_map = {
    11600: 'alpha',
    11601: 'bravo',
    11602: 'charlie',
    11603: 'delta',
    11604: 'echo'
}

SYNC_CHARS = bytearray(b'\xAB\xCD')

### API settings

api_url_midas = "https://ixion.engin.umich.edu/api/v1/packet/"
api_token = 'CxETQQavfnD0JzdMAOJOBe3r3_CPsUpmc9XpYdUP40M=|1765392176|daniilv@umich.edu'
cookies_midas = {
    '_oauth2_proxy': api_token
}

proxies = {
    "http":  "socks5h://192.168.1.245:1080",
    "https": "socks5h://192.168.1.245:1080",
}

session = requests.Session()
session.trust_env = False          # ignore HTTPS_PROXY etc
session.proxies.update(proxies)

def push_to_server(timestamp: int, packet: bytes, pid: int, sid: int,
                   rap_type: int, received: bool):
    data = {
        'data': packet.hex(),
        'flag': rap_type,
        'pid': pid,
        'sid': sid,
        'received': received,
        'recorded_at': datetime.utcfromtimestamp(timestamp / 1000.0).isoformat('T') + 'Z',
    }

    try:
        resp = session.post(
            api_url_midas,
            json=data,
            cookies=cookies_midas,
            verify=False,
            timeout=30,                # bump timeout
        )
        # print("MIDAS status:", resp.status_code)
        # print("MIDAS text:", resp.text[:500])
        return resp
    except Exception as e:
        print("ERR: Unable to upload beacon to MIDAS")
        print("Exception:", repr(e))
        return None

# # This is a copycat function from server.py
# def push_to_server(timestamp: int, packet: bytes, pid: int, sid: int,
#                    rap_type: int, received: bool):
#     data = {
#         'data':
#             packet.hex(),
#         'flag':
#             rap_type,
#         'pid':
#             pid,
#         'sid':
#             sid,
#         'received':
#             received,
#         'recorded_at':
#             datetime.utcfromtimestamp(timestamp / 1000.0).isoformat('T') + 'Z',
#     }
    
#     # Push beacon to MIDAS (make an API request)
#     response = requests.post(api_url_midas, json=data, cookies=cookies_midas, verify=False)
#     #print(response.text)

def listen(port):
    try:
        team = port_team_map.get(port, "unknown")
        filename = f"packets/packets_{team}.csv"

        # Check if file exists; if not, create it and write the header
        if not os.path.isfile(filename):
            with open(filename, 'w', newline='') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(['timestamp', 'packet'])
        
        while True:
            sock = create_connection(('127.0.0.1', port))

            while True:
                packet = sock.recv(4096)
                if not packet:
                    break
                sync_index = packet.find(SYNC_CHARS)
                if sync_index < 0:
                    continue
                
                timestamp = int(datetime.now().timestamp() * 1e3) # from tcp.py

                try:

                    print(datetime.now())
                    print(packet)

                    # Remove first 4 bytes (RadioHead header that Adafruit LoRas use)
                    packet_clean = packet[4:]
                    
                    # Decode RAP packet
                    packet_clean, rap, pid, sid, rap_type = decode_rap(packet_clean) # from manage.py

                    print(f"Packet from sid {sid}:")
                    print(f"Received {len(packet_clean)} bytes")
                    print(packet_clean.hex(), '\n\n')

                    # Team Alpha25
                    if sid == 28:
                        with open("Alpha25_beacons.txt", 'a') as f:
                            f.write(packet_clean.hex() + '\n\n')
                    # Team Bravo25
                    if sid == 29:
                        with open("Bravo25_beacons.txt", 'a') as f:
                            f.write(packet_clean.hex() + '\n\n')
                    # Team Charlie25
                    if sid == 30:
                        with open("Charlie25_beacons.txt", 'a') as f:
                            f.write(packet_clean.hex() + '\n\n')
                    # Team Delta25
                    if sid == 31:
                        with open("Delta25_beacons.txt", 'a') as f:
                            f.write(packet_clean.hex() + '\n\n')
                    # Team Echo25
                    if sid == 32:
                        with open("Echo25_beacons.txt", 'a') as f:
                            f.write(packet_clean.hex() + '\n\n')

                    # Push beacon to MIDAS
                    if (rap is not None) :
                        push_to_server(timestamp, packet_clean, pid, sid, rap_type, True)
                
                except Exception as e:
                    print(e)
                    pass
                

    except Exception as e:
        print(e)
        pass
        #_exit(1)

# Define the ports you want to listen on
ports = [11600, 11601, 11602, 11603, 11604]

# Create and start a thread for each port
threads = []
for port in ports:
    thread = Thread(target=listen, args=(port,))
    thread.start()
    threads.append(thread)

# Join all threads
for thread in threads:
    thread.join()
