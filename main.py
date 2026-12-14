"""
Connections: HC-SR501 PIR + LDR to Raspberry Pi Pico W
 * PIR VCC -> VBUS (5V, physical pin 40)
 * PIR GND -> GND (physical pin 3)
 * PIR OUT -> GP0 (physical pin 1)
 * LDR     -> GP26 / ADC0 (physical pin 31)

Wifi komt via bluetooth onboarding (drivers/ble_driver.py, alleen voor de setup).
Daarna gaat de data via MQTT naar de broker, niet meer via bluetooth.
"""
import asyncio
import json
import time
from machine import Pin, ADC # pyright: ignore[reportMissingImports]
from simple import MQTTClient # pyright: ignore[reportMissingImports]
import config
import ble_driver
from wifi_driver import connect_wifi, laad_wifi, bewaar_wifi

# Constants for MQTT Topics
MQTT_TOPIC_OUTPUT = 'pico/output'

# MQTT Parameters
MQTT_SERVER = config.mqtt_server
MQTT_PORT = 0
MQTT_USER = config.mqtt_username
MQTT_PASSWORD = config.mqtt_password
MQTT_CLIENT_ID = b"raspberrypi_picow"
MQTT_KEEPALIVE = 7200
MQTT_SSL = False
MQTT_SSL_PARAMS = {'server_hostname': MQTT_SERVER}

meet_interval = 2 # seconden

pir = Pin(0, Pin.IN, Pin.PULL_DOWN)
ldr = ADC(Pin(26))

laatste_pir = None
volgende_meting = 0

#functions
def mqtt_verbinden():
    client = MQTTClient(client_id=MQTT_CLIENT_ID,
                        server=MQTT_SERVER,
                        port=MQTT_PORT,
                        user=MQTT_USER,
                        password=MQTT_PASSWORD,
                        keepalive=MQTT_KEEPALIVE,
                        ssl=MQTT_SSL,
                        ssl_params=MQTT_SSL_PARAMS)
    client.connect()
    print("mqtt connected")
    return client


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


async def meet(client): # pir bij verandering meteen, anders elke meet_interval
    global laatste_pir, volgende_meting

    pir_nu = pir.value()
    veranderd = pir_nu != laatste_pir

    if not veranderd and time.time() < volgende_meting:
        return

    laatste_pir = pir_nu
    volgende_meting = time.time() + meet_interval

    data = {"pir": pir_nu, "ldr": ldr.read_u16()}
    client.publish(MQTT_TOPIC_OUTPUT, json.dumps(data)) # OSError = mqtt weg, main regelt dat
    print(MQTT_TOPIC_OUTPUT, data)


async def main():
    if not await wifi_regelen():
        print("geen wifi, doei")
        return

    client = None

    while True:
        try:
            if client is None:
                client = mqtt_verbinden()

            await meet(client)
        except OSError as e: # broker of wifi ligt eruit, gewoon weer proberen
            print("mqtt kut:", e)
            client = None
            await asyncio.sleep(5)

        await asyncio.sleep_ms(200)


try:
    asyncio.run(main())
finally:
    asyncio.new_event_loop()
