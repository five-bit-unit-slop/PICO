from machine import Pin, ADC # pyright: ignore[reportMissingImports]
import utime # pyright: ignore[reportMissingImports]
import json
from drivers.wifi_driver import connect_wifi, send_data

ldr = ADC(Pin(26))
draaiknop = ADC(Pin(27))

def timestamp_now():
    t = utime.localtime()
    return "{:04d}-{:02d}-{:02d}T{:02d}:{:02d}:{:02d}".format(
        t[0], t[1], t[2], t[3], t[4], t[5]
    )

connect_wifi("ASUS_SCHOOL 5146", "5(xO3488") #this wifi endpoints is 1. not school owned and 2. is a damn fucking placeholder
device_token = "YOUR_REAL_DEVICE_TOKEN"

while True:
    data = {
        "version": "1.0",
        "request_id": str(utime.ticks_ms()),
        "timestamp": timestamp_now(),
        "device": {
            "id": "pico-001"
        },
        "action": "sensor.measurement",
        "payloads": 
        {   1: {
                "sensor": "light",
                "value": ldr.read_u16(),
                "unit": "raw",
            },
            2: {
                "sensor": "draaiknop",
                "value": draaiknop.read_u16(),
                "unit": "raw",
            }

        },
        "auth": {
            "token": device_token
        }
    }

    response = send_data(data)
    if response is not None:
        print("Server response:", response)

    else:
        print(response)
    utime.sleep(1)
    

    

