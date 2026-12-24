import unittest

from advanced_capture import configure, EFFECTS, WHITE
from camera_capture import tables


class Bus:
    def __init__(self):
        self.bank = 0
        self.reg = {(1, 4): 8, (1, 0x13): 0xE5, (1, 0x45): 0xC0}
        self.params = {}

    def read_byte_data(self, address, reg):
        return self.reg.get((self.bank, reg), 0)

    def write_byte_data(self, address, reg, value):
        if reg == 255:
            self.bank = value
        elif self.bank == 0 and reg == 0x7D:
            self.params[self.reg[0, 0x7C]] = value
            self.reg[0, 0x7C] += 1
        else:
            self.reg[self.bank, reg] = value


class AdvancedTests(unittest.TestCase):
    def test_manual(self):
        bus = Bus()
        configure(bus, exposure=1027, gain=8, flip=True, mirror=True, quality=9)
        self.assertEqual(bus.reg[1, 4], 0xDB)
        self.assertEqual(bus.reg[1, 0x45], 0xC1)
        self.assertEqual(bus.reg[1, 0x10], 0)
        self.assertEqual(bus.reg[1, 0x13], 0xE0)
        self.assertEqual(bus.reg[1, 0], 0x70)
        self.assertEqual(bus.reg[0, 0x44], 9)

    def test_independent_auto(self):
        for exposure, gain, mask in [(None, None, 5), (500, None, 4), (None, 32, 1)]:
            bus = Bus()
            configure(bus, exposure=exposure, gain=gain)
            self.assertEqual(bus.reg[1, 0x13] & 5, mask)
            if gain:
                self.assertEqual(bus.reg[1, 0], 255)
            if exposure:
                self.assertEqual(bus.reg[1, 0x10], 125)

    def test_dsp(self):
        for white in WHITE:
            for effect in EFFECTS:
                bus = Bus()
                configure(bus, white=white, effect=effect, brightness=1, saturation=-1)
                self.assertEqual(bus.params[0], EFFECTS[effect][0] | 6)
                self.assertEqual(bus.params[9], 0x30)
                self.assertEqual(bus.params[3], 0x38)
                self.assertEqual(bool(bus.reg[0, 0xC7] & 64), white != "Auto")

    def test_invalid(self):
        for kw in [dict(brightness=0, contrast=1), dict(quality=64), dict(gain=0),
                   dict(exposure=1201)]:
            with self.assertRaises(ValueError):
                configure(Bus(), **kw)

    def test_full_size(self):
        regs = dict(tables("1600x1200")[-1])
        self.assertEqual((regs[0x5A], regs[0x5B], regs[0x5C]), (144, 44, 5))
