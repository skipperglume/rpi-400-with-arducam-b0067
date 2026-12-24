"""ArduChip access with active-low software chip select on BCM17."""
from contextlib import contextmanager, ExitStack


@contextmanager
def controller(mhz=1):
    from gpiozero import DigitalOutputDevice
    from spidev import SpiDev

    with ExitStack() as stack:
        cs = DigitalOutputDevice(17, initial_value=True)
        stack.callback(cs.close)
        spi = SpiDev()
        spi.open(0, 0)
        stack.callback(spi.close)
        spi.max_speed_hz = mhz * 1_000_000
        spi.mode = 0
        spi.no_cs = True
        yield Controller(spi, cs)


class Controller:
    def __init__(self, spi, cs):
        self.spi, self.cs = spi, cs

    def transfer(self, command, length=0):
        self.cs.off()
        try:
            result = self.spi.xfer2(command)
            if not length:
                return result
            data = bytearray()
            while len(data) < length:
                data.extend(self.spi.xfer2([0] * min(4096, length - len(data))))
            return data
        finally:
            self.cs.on()

    def write(self, reg, value):
        self.transfer([reg | 0x80, value])

    def read(self, reg):
        return self.transfer([reg & 0x7F, 0])[1]

    def check(self):
        for value in (0x55, 0xAA):
            self.write(0, value)
            got = self.read(0)
            result = "PASS" if value == got else "FAIL"
            print(f"Wrote 0x{value:02X}, read 0x{got:02X}: {result}")
            if value != got:
                raise RuntimeError("SPI mismatch. Check GPIO17 and SPI wiring.")


if __name__ == "__main__":
    with controller() as chip:
        chip.check()
