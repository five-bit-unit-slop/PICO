# PICO

main:
  - wifi + mqtt: pico verbindt met het thuisnetwerk en publiceert de sensoren die je bij het flashen koos op `pico/<apparaat>/output`
  - `apparaat` is `pico-` + de unieke chip-id; die wordt bij het opstarten geprint, zodat je hem kunt registreren in MITM
  - wifi komt via **bluetooth onboarding** (`drivers/ble_driver.py`): de onboarding app stuurt `wifi,<ssid>,<wachtwoord>`, de pico zegt `ok,wifi,<ip>` terug
  - de gegevens worden in `wifi.json` bewaard, dus na een reboot geen onboarding meer
  - nog geen wifi bekend? dan adverteert ie als `PICO_setup_ble` en wacht op de onboarding app
  - bluetooth is dus alleen voor de setup, alle data gaat over MQTT
sensordrivers:
  - `drivers/button.py`: knop tussen gp14 en 3v3, interne pull-down
  - `drivers/pir.py`: hc-sr501 pir, out op gp0
  - `drivers/ldr.py`: ldr op gp26 / adc0
losse voorbeelden:
  - laser.py: leest de output van een ldr en waar een HW-493 laser op staat
  - HC-SR501.py: laat zien of een HC-SR501 PIR sensor beweging detecteert of niet

## sensoren kiezen

Bij het flashen vraagt `deploy_scripts/deploy_pico.py` welke sensoren eraan hangen. Je kunt ze ook direct meegeven:

```bash
python deploy_scripts/deploy_pico.py COM3 pir,ldr,button
```

De keuze komt in `config.py` als `sensoren = [...]`. `main.py` importeert alleen die drivers en publiceert alleen die waardes. Leeg antwoorden in de prompt betekent alles.

## onboarding protocol

```text
app -> pico   wifi,<ssid>,<wachtwoord>
pico -> app   ok,bezig
pico -> app   ok,wifi,<ip>            gelukt
pico -> app   err,wifi,geen verbinding   wachtwoord fout / te ver weg
```

Na een geslaagde onboarding gaat de BLE radio uit (anders jankt de wifi/mqtt kant) en publiceert de pico op `pico/<apparaat>/output`. Dit is het voorbeeld met alle drie de sensoren:

```json
{"pir": 1, "ldr": 41233, "button": 0}
```

## broker discovery

Het broker-ip staat niet meer vast: na het verbinden vraagt de pico via udp broadcast (`DMZ_DISCOVER_V1` op poort 5005) waar de dmz is. De dmz (`bridge.py`) antwoordt met het ip van de interface waar de vraag binnenkwam, de mqtt-poort en de broker-login. De pico bewaart dat in `broker.json`, dus een nieuw dhcp-ip van de pi maakt niet uit en de login hoeft niet meer in de firmware. `config.mqtt_server` is alleen nog de terugval als er niemand antwoordt. Let op: die login gaat als platte tekst over udp, iedereen op de lan kan hem opvragen.

Let op: wifi power-save moet uit, anders mist de pico de udp-antwoorden en blijft mqtt hangen. De pico doet dat zelf na het verbinden (`wlan.config(pm=0)` in `wifi_driver.py`); op de pi zet je het in het NetworkManager-profiel:

```bash
sudo nmcli con mod "<wifi-ssid>" wifi.powersave 2
sudo nmcli con up "<wifi-ssid>"
```

Opnieuw onboarden? `wifi.json` weggooien en de pico rebooten, dan vraagt ie weer om wifi via bluetooth.

## nus-server op de pico zetten

Een keer vanaf de pc, met de pico aan usb:

```bash
pip install nus-server
nus-server install --port /dev/ttyACM0     # windows: --port COM3
nus-server status --port /dev/ttyACM0      # checken of t er echt op staat
```

Dan staat `nus_server` in `/lib`. `drivers/*.py` (ble_driver, wifi_driver, simple, button/pir/ldr) moeten zoals altijd gewoon op de root van de pico staan, anders jankt de import.

`config.py` heeft geen mqtt-login meer nodig: die komt via discovery. `config.mqtt_server` is alleen de terugval als er niemand antwoordt (kopieer `config.example.py`). Staat daar nog een `wifi_ssid`/`wifi_password` in, dan pakt ie die als `wifi.json` nog leeg is (handige fallback, geen verplichting). In `config.sensoren` staat welke drivers gebruikt worden; het flashscript zet die lijst voor je neer.

## Misschien handig

- MQTT
  - Broker
  - subscribe
