"""
Sensoren voor de Raspberry Pi Pico W. Welke er gebruikt worden kies je tijdens het
flashen (deploy_scripts/deploy_pico.py) en staat daarna in config.sensoren.

 * PIR VCC -> VBUS (5V, physical pin 40)
 * PIR GND -> GND (physical pin 3)
 * PIR OUT -> GP0 (physical pin 1)
 * LDR     -> GP26 / ADC0 (physical pin 31)
 * Knop    -> GP14 (physical pin 19) en 3V3 OUT (physical pin 36)
             interne pull-down, dus 0 = los, 1 = ingedrukt

Wifi komt via bluetooth onboarding (drivers/ble_driver.py, alleen voor de setup).
Daarna gaat de data via MQTT naar de broker, niet meer via bluetooth.
"""
import asyncio
import json
import time
import binascii
from machine import unique_id # pyright: ignore[reportMissingImports]
from simple import MQTTClient # pyright: ignore[reportMissingImports]
import config
import ble_driver
import discovery
from wifi_driver import connect_wifi, laad_wifi, bewaar_wifi

SENSOREN = getattr(config, "sensoren", ["pir", "ldr", "button"]) # oude config: gewoon alles

if "pir" in SENSOREN:
    import pir

if "ldr" in SENSOREN:
    import ldr

if "button" in SENSOREN:
    import button

# Constants for MQTT Topics
apparaat = "pico-" + binascii.hexlify(unique_id()).decode()
print("apparaat:", apparaat)
MQTT_TOPIC_OUTPUT = ("pico/" + apparaat + "/output").encode()

# MQTT Parameters
MQTT_USER = getattr(config, "mqtt_username", None) or None # alleen terugval, normaal komt ie van discovery
MQTT_PASSWORD = getattr(config, "mqtt_password", None) or None
MQTT_CLIENT_ID = apparaat.encode()
MQTT_KEEPALIVE = 7200
MQTT_SSL = False

meet_interval = 2 # seconden

laatste = {} # vorige waarde per sensor, voor de rising edge
volgende_meting = 0

#functions
def mqtt_verbinden(server, poort, gebruiker, wachtwoord): # broker en login komen van discovery
    client = MQTTClient(client_id=MQTT_CLIENT_ID,
                        server=server,
                        port=poort,
                        user=gebruiker,
                        password=wachtwoord,
                        keepalive=MQTT_KEEPALIVE,
                        ssl=MQTT_SSL,
                        ssl_params={'server_hostname': server})
    try:
        client.connect(timeout=10)
    except Exception:
        try:
            client.sock.close() # socket blijft anders hangen
        except Exception:
            pass
        raise
    print("mqtt connected")
    return client


def broker_gegevens(): # dmz geeft ip + login terug, config is alleen terugval
    broker = discovery.broker(fallback=config.mqtt_server)

    return (broker["ip"], broker["poort"],
            broker["user"] or MQTT_USER,
            broker["password"] or MQTT_PASSWORD)


async def wifi_regelen(): # eerst wifi.json, dan config.py, dan pas bluetooth onboarding
    wifi = laad_wifi()

    if wifi is None and getattr(config, "wifi_ssid", ""):
        print("nog geen wifi.json, ik pak de oude uit config.py")
        wifi = {"ssid": config.wifi_ssid, "password": config.wifi_password}

    if wifi is not None:
        ip = connect_wifi(wifi["ssid"], wifi["password"])

        if ip is not None:
            print("ip:", ip)
            return True

        print("opgeslagen wifi werkt niet, onboarding opnieuw")

    wifi = await ble_driver.onboarding() # bluetooth, alleen voor de setup

    if wifi is None:
        return False

    bewaar_wifi(wifi["ssid"], wifi["password"])
    print("ip:", wifi["ip"]) # onboarding heeft al verbonden, dus niet nog een keer
    return True


def lees_sensoren(): # alleen de sensoren die bij het flashen gekozen zijn
    data = {}

    if "pir" in SENSOREN:
        data["pir"] = pir.lees()

    if "ldr" in SENSOREN:
        data["ldr"] = ldr.lees()

    if "button" in SENSOREN:
        data["button"] = button.lees()

    return data


async def meet(client): # pir of knop bij verandering meteen, ldr elke meet_interval
    global laatste, volgende_meting

    data = lees_sensoren()
    veranderd = False

    for naam in ("pir", "button"): # ldr verandert altijd, die gaat gewoon op de interval mee
        if naam in data and data[naam] != laatste.get(naam):
            veranderd = True

    if not veranderd and time.ticks_diff(time.ticks_ms(), volgende_meting) < 0:
        return

    laatste.update(data)
    volgende_meting = time.ticks_add(time.ticks_ms(), meet_interval * 1000)

    client.publish(MQTT_TOPIC_OUTPUT, json.dumps(data).encode()) # OSError = mqtt weg, main regelt dat
    print(MQTT_TOPIC_OUTPUT, data)


async def main():
    if not await wifi_regelen():
        print("geen wifi, doei")
        return

    server, poort, mqtt_user, mqtt_password = broker_gegevens() # pi kan verhuizen, dus geen vast ip
    print("mqtt broker:", server, poort)

    client = None

    while True:
        try:
            if client is None:
                client = mqtt_verbinden(server, poort, mqtt_user, mqtt_password)

            await meet(client)
        except OSError as e: # broker of wifi ligt eruit, gewoon weer proberen
            print("mqtt kut:", e)
            client = None
            server, poort, mqtt_user, mqtt_password = broker_gegevens() # misschien nieuw ip of login
            await asyncio.sleep(5)

        await asyncio.sleep_ms(200)


try:
    asyncio.run(main())
finally:
    asyncio.new_event_loop()
