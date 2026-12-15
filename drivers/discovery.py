# zoek de dmz via udp broadcast, want de pi krijgt steeds een ander ip
import json
import network
import socket
import time

# vars
PORT = 5005
MAGIC = b"DMZ_DISCOVER_V1"
CACHE_FILE = "broker.json"
MQTT_PORT = 1883

# functions
def broadcast_adressen(): # 255.255.255.255 en het subnet broadcast adres
    adressen = ["255.255.255.255"]

    try:
        ip, mask, _, _ = network.WLAN(network.STA_IF).ifconfig()
        subnet = ".".join(str(int(i) | (255 - int(m))) for i, m in zip(ip.split("."), mask.split(".")))

        if subnet != adressen[0]:
            adressen.append(subnet)
    except Exception:
        pass

    return adressen


def zoek(timeout=4, pogingen=3): # dict met ip/poort/login, of None
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

    try:
        for _ in range(pogingen):
            for doel in broadcast_adressen():
                try:
                    sock.sendto(MAGIC, (doel, PORT))
                except OSError:
                    pass

            eind = time.ticks_add(time.ticks_ms(), int(timeout * 1000 / pogingen)) # time.time() sprong 40 sec, dus ticks

            while time.ticks_diff(eind, time.ticks_ms()) > 0:
                sock.settimeout(max(0.1, time.ticks_diff(eind, time.ticks_ms()) / 1000))

                try:
                    data, _ = sock.recvfrom(512)
                except OSError: # timeout
                    break

                try:
                    antwoord = json.loads(data.decode("utf-8"))
                except ValueError:
                    continue

                if antwoord.get("service") == "dmz" and antwoord.get("ip"):
                    return {
                        "ip": antwoord["ip"],
                        "poort": int(antwoord.get("mqtt_port", MQTT_PORT)),
                        "user": antwoord.get("mqtt_user"), # dmz stuurt z'n broker-login mee
                        "password": antwoord.get("mqtt_password"),
                    }
    finally:
        sock.close()

    return None


def broker(fallback=None, timeout=4): # zelfde als zoek, met cache als de dmz ff weg is
    gevonden = zoek(timeout=timeout)

    if gevonden:
        try:
            with open(CACHE_FILE, "w") as f:
                json.dump(gevonden, f) # ip + login, dan werkt t na een reboot ook zonder dmz
        except OSError:
            pass

        return gevonden

    try:
        with open(CACHE_FILE) as f:
            cache = json.load(f)
    except (OSError, ValueError):
        cache = {}

    if cache.get("ip"):
        print("discovery: niemand gevonden, oude gegevens uit cache:", cache["ip"])

        return {
            "ip": cache["ip"],
            "poort": cache.get("poort", MQTT_PORT),
            "user": cache.get("user"),
            "password": cache.get("password"),
        }

    print("discovery: niemand gevonden, terug naar config")
    return {"ip": fallback, "poort": MQTT_PORT, "user": None, "password": None}
