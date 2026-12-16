"""
Wifi onboarding over bluetooth (Nordic UART Service, via nus_server).
Bluetooth wordt ALLEEN hiervoor gebruikt, de data gaat daarna via MQTT.

De app stuurt:       broker,<json>       ip + mqtt-login van de dmz
                     wifi,<ssid>,<wachtwoord>
Wij antwoorden:      ok,broker           broker.json bewaard
                     ok,bezig
                     ok,wifi,<ip>        als t gelukt is
                     err,wifi,<wat>      als t niet gelukt is
"""
import asyncio
import json
from nus_server import NUSServer # pyright: ignore[reportMissingImports]
from discovery import CACHE_FILE
from wifi_driver import connect_wifi

NAAM = "PICO_setup_ble"
TIMEOUT = None # in setup mode blijven wachten tot de onboarding app langskomt


def bewaar_broker(tekst): # de app weet waar de dmz is, dus die geven we via ble door
    try:
        broker = json.loads(tekst)
    except ValueError:
        return False

    if not isinstance(broker, dict) or not broker.get("ip"):
        return False

    try:
        gegevens = {
            "ip": str(broker["ip"]),
            "poort": int(broker.get("poort", 1883)),
            "user": broker.get("user") or "",
            "password": broker.get("password") or ""
        }

        with open(CACHE_FILE, "w") as f:
            json.dump(gegevens, f) # zelfde bestand als discovery gebruikt
    except (OSError, TypeError, ValueError):
        return False

    return True


async def onboarding(timeout=TIMEOUT): # geeft {"ssid":.., "password":.., "ip":..} of None
    nus = NUSServer(name=NAAM)
    await nus.start()
    print("bluetooth setup, advertising als", nus.advertised_name)

    try:
        while True:
            if not nus.is_connected():
                print("wacht op de dmz...")

                if not await nus.wait_for_connection(timeout):
                    print("niemand kwam opdagen")
                    return None

            if not nus.any():
                await asyncio.sleep_ms(50)
                continue

            regel = (await nus.readline()).decode("utf-8").strip()
            print("<-", regel)

            if regel.startswith("broker,"):
                if bewaar_broker(regel.split(",", 1)[1]):
                    await nus.write("ok,broker\n")
                else:
                    await nus.write("err,broker,ongeldig\n")
                continue

            if not regel.startswith("wifi,"):
                await nus.write("err,onbekend," + regel + "\n")
                continue

            delen = regel.split(",")

            if len(delen) < 3:
                await nus.write("err,wifi,te weinig\n")
                continue

            ssid = delen[1]
            password = ",".join(delen[2:]) # wachtwoord mag best een komma hebben

            await nus.write("ok,bezig\n")
            ip = connect_wifi(ssid, password)

            if ip is None: # wachtwoord fout of te ver weg, dmz mag t nog een keer proberen
                await nus.write("err,wifi,geen verbinding\n")
                continue

            await nus.write("ok,wifi," + ip + "\n")
            await asyncio.sleep_ms(200) # ff tijd om t antwoord eruit te krijgen
            return {"ssid": ssid, "password": password, "ip": ip}
    finally:
        await nus.close() # radio vrij, anders jankt de wifi/mqtt kant
