# ldr op gp26 / adc0 (fysieke pin 31)
from machine import ADC, Pin # pyright: ignore[reportMissingImports]

ldr = ADC(Pin(26))


def lees():
    return ldr.read_u16()
