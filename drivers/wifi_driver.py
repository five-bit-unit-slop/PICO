import network # pyright: ignore[reportMissingImports]
import socket
import time
import json

PORT = 8080
BUFFER_SIZE = 1024
SERVER_IP = "192.168.137.1"
WIFI_FILE = "wifi.json"
SENDER = None  # Global variable to store the sender address for responses

def connect_wifi(ssid, password, timeout=15): # geeft de ip terug, of None als t niet lukt
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(ssid, password)

    while not wlan.isconnected() and timeout > 0:
        time.sleep(1)
        timeout -= 1

    if not wlan.isconnected():
        print("wifi lukt niet")
        return None

    try:
        wlan.config(pm=0) # power save uit, anders mist de pico udp antwoorden en mqtt
    except (OSError, ValueError):
        pass

    print("Connected:", wlan.ifconfig())
    time.sleep(1) # link even laten settelen voordat we udp/mqtt doen
    return wlan.ifconfig()[0]

def bewaar_wifi(ssid, password): # zodat we na een reboot niet weer hoeven te onboarden
    with open(WIFI_FILE, "w") as f:
        json.dump({"ssid": ssid, "password": password}, f)

def laad_wifi(): # None als er nog niks bekend is
    try:
        with open(WIFI_FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None

def send_data(data):
    global SERVER_IP, PORT, BUFFER_SIZE, SENDER
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp.settimeout(3)

    try:
        payload = json.dumps(data).encode("utf-8")
        udp.sendto(payload, (SERVER_IP, PORT))
        response, SENDER = udp.recvfrom(BUFFER_SIZE)
        return response.decode("utf-8")
    
    except OSError as e:
        print("UDP error:", e)
        return None
    
    finally:
        udp.close()
