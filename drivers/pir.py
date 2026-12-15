# hc-sr501 pir: out op gp0 (fysieke pin 1), voeding 5v van vbus (pin 40)
from machine import Pin # pyright: ignore[reportMissingImports]

sensor = Pin(0, Pin.IN, Pin.PULL_DOWN)


def lees():
    return sensor.value()
