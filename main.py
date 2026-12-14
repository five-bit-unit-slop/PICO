import asyncio
import bluetooth
import aioble

ble_device_name = "PICO_setup_ble"
advertising_interval_us = 250000

ble_service_uuid = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
dmz_to_pico_uuid = bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E")
pico_to_dmz_uuid = bluetooth.UUID("6E400003-B5A3-F393-E0A9-E50E24DCCA9E")

ble_service = aioble.Service(ble_service_uuid)

dmz_to_pico_characteristic = aioble.Characteristic(
    ble_service,
    dmz_to_pico_uuid,
    write=True
)

pico_to_dmz_characteristic = aioble.Characteristic(
    ble_service,
    pico_to_dmz_uuid,
    notify=True
)

# register the service before advertising
aioble.register_services(ble_service)


async def advertise():
    print("Starting BLE advertising...")

    while True:
        # advertise until a BLE device connects
        connection = await aioble.advertise(
            advertising_interval_us,
            name=ble_device_name,
            services=[ble_service_uuid]
        )

        print("Connected:", connection.device)

        # wait until the connected device disconnects
        await connection.disconnected()

        print("Disconnected. Restarting advertising...")


async def main():
    await advertise()


try:
    asyncio.run(main())
finally:
    asyncio.new_event_loop()