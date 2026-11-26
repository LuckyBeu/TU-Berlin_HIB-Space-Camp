"""Glove hardware interface: fingertip buttons and LEDs via Raspberry Pi GPIO."""
import RPi.GPIO as GPIO


class Glove:
    """Reads the glove's fingertip buttons and controls its LEDs."""

    def __init__(self, button_pins, led_pins):
        """Configure button inputs (pull-up) and LED outputs.

        button_pins/led_pins: dicts of name -> BCM pin, e.g. {"button1": 17}.
        """
        self.button_pins = button_pins
        self.led_pins = led_pins
        GPIO.setmode(GPIO.BCM)
        # config button GPIOs
        for pin in self.button_pins.values():
            GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        
        # config LED GPIOs
        for pin in self.led_pins.values():
            GPIO.setup(pin, GPIO.OUT, initial=GPIO.LOW)

    def read_buttons(self):
        """Return a dict of name -> True when that button is pressed."""
        return {
            name: GPIO.input(pin) == GPIO.LOW
            for name, pin in self.button_pins.items()
        }

    def set_led(self, name, on):
        """Turn a single named LED on or off."""
        GPIO.output(self.led_pins[name], GPIO.HIGH if on else GPIO.LOW)

    def set_leds(self, names, on=True):
        """Turn each LED in names on (or off)."""
        for name in names:
            self.set_led(name, on)

    def all_leds_off(self):
        """Turn every glove LED off."""
        for name in self.led_pins:
            self.set_led(name, False)

    def cleanup(self):
        """Release all GPIO resources."""
        GPIO.cleanup()