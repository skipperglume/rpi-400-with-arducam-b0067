"""Experimental OV2640 controls for the advanced comparison notebook."""
from datetime import datetime
import json
import sys
import time

from camera_capture import ADDR, ROOT, adjust, capture, controller, initialize, jpeg, tables

WHITE = {"Auto": (), "Sunny": (94, 65, 84), "Cloudy": (101, 65, 79),
         "Office": (82, 65, 102), "Home": (66, 63, 113)}
EFFECTS = {"Normal": (0, 128, 128), "Negative": (64, 128, 128),
           "Monochrome": (24, 128, 128), "Red": (24, 64, 192),
           "Green": (24, 64, 64), "Blue": (24, 160, 64), "Sepia": (24, 64, 166)}
SIZES = ("320x240", "640x480", "1600x1200")


def configure(bus, *, brightness=None, contrast=None, saturation=None,
              exposure=None, gain=None, white="Auto", quality=12,
              mirror=False, flip=False, effect="Normal"):
    """None leaves a tone preset unset, or enables automatic exposure/gain."""
    if brightness is not None and contrast is not None:
        raise ValueError("Brightness and contrast share DSP parameters. Choose one.")
    if any(v is not None and v not in range(-2, 3) for v in (brightness, contrast, saturation)):
        raise ValueError("Invalid tone level")
    if exposure is not None and exposure not in range(1, 1201):
        raise ValueError("Exposure must be 1–1200")
    if gain is not None and gain not in range(1, 33):
        raise ValueError("Gain must be 1–32")
    if quality not in range(1, 64) or white not in WHITE or effect not in EFFECTS:
        raise ValueError("Invalid quality, white balance or effect")

    def write(reg, value):
        bus.write_byte_data(ADDR, reg, value)

    def update(reg, mask, bits):
        old = bus.read_byte_data(ADDR, reg)
        write(reg, (old & ~mask) | (bits & mask))

    write(0xFF, 1)
    update(0x13, 5, (1 if exposure is None else 0) | (4 if gain is None else 0))
    update(4, 0xD0, (0x80 if mirror else 0) | (0x50 if flip else 0))
    if exposure is not None:
        update(4, 3, exposure)
        write(0x10, (exposure >> 2) & 255)
        update(0x45, 0x3F, exposure >> 10)
    if gain is not None:
        # Each enabled upper bit doubles the gain. Low nibble adds sixteenths.
        stages = min(4, gain.bit_length() - 1)
        fine = min(15, (gain * 16 >> stages) - 16)
        write(0, ((1 << stages) - 1) << 4 | fine)

    write(0xFF, 0)
    if exposure is not None:
        update(0xC2, 0xC0, 0x40)  # Disable DSP AEC and select sensor exposure
    update(0xC7, 0x40, 0x40 if white != "Auto" else 0)
    for reg, value in enumerate(WHITE[white], 0xCC):
        write(reg, value)
    write(0x44, quality)

    # Stage each DSP parameter block, then select the active functions together.
    mode, u, v = EFFECTS[effect]
    for name, level, mask in (("brightness", brightness, 4), ("contrast", contrast, 4),
                              ("saturation", saturation, 2)):
        if level is not None:
            adjust(bus, name, level)
            mode |= mask
    write(0x7C, 0)
    write(0x7D, mode)
    write(0x7C, 5)
    write(0x7D, u)
    write(0x7D, v)


def frame_bytes(size, mhz, settle, **settings):
    from smbus import SMBus

    if size not in SIZES or mhz not in (1, 2, 4) or not 0 <= settle <= 10:
        raise ValueError("Invalid resolution, SPI speed or settling time")
    groups = tables(size)
    with controller(mhz) as chip:
        bus = SMBus(1)
        try:
            initialize(chip, bus, groups, False)
            configure(bus, **settings)
            time.sleep(settle)
            frame = jpeg(capture(chip), size)
        finally:
            bus.close()
    return bytes(frame)


def take(size, mhz, settle, **settings):
    frame = frame_bytes(size, mhz, settle, **settings)
    folder = ROOT / "captures"
    folder.mkdir(exist_ok=True)
    path = folder / f"advanced_{datetime.now():%Y-%m-%d_%H-%M-%S_%f}.jpg"
    with path.open("xb") as stream:
        stream.write(frame)
    return path


if __name__ == "__main__":
    print(take(**json.loads(sys.argv[1])))
