# knop tussen gp14 (fysieke pin 19) en 3v3 out (pin 36), interne pull-down
from machine import Pin # pyright: ignore[reportMissingImports]

knop = Pin(14, Pin.IN, Pin.PULL_DOWN)


def lees():
    return knop.value()
