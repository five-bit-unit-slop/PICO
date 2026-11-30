import asyncio
from bleak import BleakScanner

async def main():
    print("Scanning for BLE devices...")

    devices = await BleakScanner.discover(timeout=10, return_adv=True)

    for device, advertisement in devices.values():
        print(f"Name: {device.name or advertisement.local_name} | Address: {device.address} | RSSI: {advertisement.rssi} dBm")

    sensor = next(
        (device for device, adv in devices.values()
         if device.name == "sensor one" or adv.local_name == "sensor one"),
        None
    )

    if sensor:
        print("\nSUCCESS: Pico detected!")
    else:
        print("\nFAILED: sensor one not found.")

asyncio.run(main())