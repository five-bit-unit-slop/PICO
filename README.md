# PICO

main:
  - wifi + mqtt: pico verbindt met het thuisnetwerk en publiceert de sensoren die je bij het flashen koos op `pico/<apparaat>/output`
  - `apparaat` is `pico-` + de unieke chip-id; die wordt bij het opstarten geprint, zodat je hem kunt registreren in MITM
  - wifi komt via **bluetooth onboarding** (`drivers/ble_driver.py`): de onboarding app stuurt `wifi,<ssid>,<wachtwoord>`, de pico zegt `ok,wifi,<ip>` terug
  - kent de onboarding app de dmz, dan stuurt die eerst `broker,<json>` met het dmz-ip en de mqtt-login; de pico bewaart dat in `broker.json`
  - de gegevens worden in `wifi.json` bewaard, dus na een reboot geen onboarding meer
  - nog geen wifi bekend? dan adverteert ie als `PICO_setup_ble` en wacht op de onboarding app
  - bluetooth is dus alleen voor de setup, alle data gaat over MQTT
sensordrivers:
  - `drivers/button.py`, `drivers/pir.py` en `drivers/ldr.py`: zie [sensoren aansluiten](#sensoren-aansluiten)
losse voorbeelden:
  - laser.py: leest de output van een ldr en waar een HW-493 laser op staat
  - HC-SR501.py: laat zien of een HC-SR501 PIR sensor beweging detecteert of niet

## sensoren aansluiten

De firmware heeft drie sensordrivers. Je kiest bij het flashen welke eraan hangen.

| sensor | driver | signaalpin | aansluiting | bijzonderheden |
|---|---|---|---|---|
| knop | `button.py` | GP14 (fysieke pin 19) | tussen GP14 en 3V3(OUT) (pin 36) | interne pull-down, 0 = los, 1 = ingedrukt |
| PIR HC-SR501 | `pir.py` | GP0 (fysieke pin 1) | VCC naar VBUS (pin 40, 5V), GND naar GND (pin 3 of 38), OUT naar GP0 | OUT is 3.3V, geef hem na het aanzetten even een minuut |
| LDR | `ldr.py` | GP26 / ADC0 (fysieke pin 31) | 3V3(OUT) (pin 36) naar de LDR, LDR naar GP26, GP26 met 10kΩ naar GND (pin 38) | spanningsdeler, waarde 0 tot 65535 |

Gebruik voor de 3.3V-kant 3V3(OUT) op pin 36, niet 3V3_EN op pin 37.

### knop

```text
GP14 (pin 19) ---- knop ---- 3V3(OUT) (pin 36)
```

Geen weerstand nodig: de pico gebruikt de interne pull-down. Los is 0, ingedrukt is 1.

### PIR

```text
HC-SR501          pico
VCC       ----    VBUS (pin 40, 5V)
GND       ----    GND (pin 3 of 38)
OUT       ----    GP0 (pin 1)
```

De HC-SR501 werkt op 5V en geeft 3.3V op OUT, dus die kan direct op de pico.

### LDR

```text
3V3(OUT) (pin 36) ---- LDR ----+---- GP26 / ADC0 (pin 31)
                               |
                             10kΩ
                               |
                              GND (pin 38)
```

Met meer licht wordt de waarde hoger. Draai je de LDR en de weerstand om, dan wordt het omgekeerd.

`laser.py` is een los voorbeeld en geen driver voor de flash-wizard. Het gebruikt GP26 voor de LDR en GP0 als uitgang voor de laser, dus niet samen met de PIR op GP0. Een potentiometer op GP27 / ADC1 staat in de TI-docs, maar deze firmware leest hem niet uit.

## sensoren kiezen

Bij het flashen vraagt de [deploy-wizard](https://github.com/five-bit-unit-slop/deploy_scripts) welke sensoren eraan hangen. Run hem vanuit de deploy_scripts-repo. Je kunt de sensoren ook direct meegeven:

```bash
python deploy_pico.py COM3 pir,ldr,button
```

De keuze komt in `config.py` als `sensoren = [...]`. `main.py` importeert alleen die drivers en publiceert alleen die waardes. Leeg antwoorden in de prompt betekent alles.

## onboarding protocol

```text
app -> pico   broker,<json>           ip + poort + mqtt-login van de dmz
pico -> app   ok,broker               broker.json bewaard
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

Het broker-ip staat niet meer vast. De tkinter app vraagt via udp broadcast (`DMZ_DISCOVER_V1` op poort 5005) waar de dmz is; de dmz (`bridge.py`) antwoordt met het ip van de interface waar de vraag binnenkwam, de mqtt-poort en de broker-login. De app stuurt die gegevens tijdens de bluetooth onboarding als `broker,<json>` naar de pico, ook als de pico en de pc op verschillende subnetten zitten. De pico bewaart ze in `broker.json`, dus een nieuw dhcp-ip van de pi maakt niet uit en de login hoeft niet meer in de firmware. Zelf vindt de pico de dmz ook nog via udp broadcast (`DMZ_DISCOVER_V1`), met `broker.json` als cache en `config.mqtt_server` als laatste terugval. Let op: die login gaat als platte tekst over udp en ble, iedereen op de lan kan hem opvragen.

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
