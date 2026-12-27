"""Capture OV2640 JPEGs on a Raspberry Pi 400 with a B0067."""
import argparse
import json
from datetime import datetime
from io import BytesIO
from pathlib import Path
import re
import time

from PIL import Image
from camera_spi_test import controller

ROOT = Path(__file__).resolve().parent
HEADER = ROOT / "arducam-source/ArduCAM/ov2640_regs.h"
ADDR = 0x30


def tables(size):
    text = HEADER.read_text(encoding="latin-1")
    text = re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.S)
    groups = []
    for name in ("JPEG_INIT", "YUV422", "JPEG", size + "_JPEG"):
        match = re.search(r"\bOV2640_" + name + r"\s*\[\]\s*(?:PROGMEM\s*)?=\s*\{(.*?)\}\s*;", text, re.S)
        if not match:
            raise ValueError(f"Missing OV2640_{name}")
        body = match[1]
        pair = r"\{\s*(0x[\da-f]+|\d+)\s*,\s*(0x[\da-f]+|\d+)\s*\}"
        values = [(int(a, 0), int(b, 0)) for a, b in re.findall(pair, body, re.I)]
        if (re.sub(pair, "", body, flags=re.I).replace(",", "").strip()
                or len(values) < 2 or values[-1] != (255, 255)):
            raise ValueError(f"Invalid table OV2640_{name}")
        groups.append(values[:-1])
    return groups


def initialize(chip, bus, groups, check_auto):
    def write(reg, value):
        bus.write_byte_data(ADDR, reg, value)

    def read(reg):
        return bus.read_byte_data(ADDR, reg)

    chip.write(0x07, 0x80)
    time.sleep(0.1)
    chip.write(0x07, 0)
    time.sleep(0.1)
    chip.check()
    write(0xFF, 1)
    sensor = read(0x0A) << 8 | read(0x0B)
    if sensor not in (0x2641, 0x2642):
        raise RuntimeError(f"Unexpected sensor ID 0x{sensor:04X}")
    write(0x12, 0x80)
    time.sleep(0.1)
    for index, group in enumerate(groups):
        if index == 3:
            write(0xFF, 1)
            write(0x15, 0)
        for reg, value in group:
            write(reg, value)
    if check_auto:
        bank = read(0xFF)
        try:
            write(0xFF, 1)
            com8 = read(0x13)
            print("Auto exposure:", bool(com8 & 1))
            print("Auto gain:", bool(com8 & 4))
        finally:
            write(0xFF, bank)


def capture(chip):
    chip.write(0x04, 1)  # Clear FIFO
    chip.write(0x04, 2)  # Start capture
    deadline = time.monotonic() + 5
    while not chip.read(0x41) & 8:
        if time.monotonic() >= deadline:
            raise TimeoutError("Capture did not complete in five seconds")
        time.sleep(0.01)
    length = sum(chip.read(0x42 + i) << (8 * i) for i in range(3)) & 0x7FFFFF
    if not 4 <= length < 0x7FFFFF:
        raise ValueError(f"Invalid FIFO length {length}")
    return chip.transfer([0x3C], length)


def jpeg(data, size):
    start = data.find(b"\xff\xd8")
    end = data.find(b"\xff\xd9", start + 2)
    if start < 0 or end < 0:
        raise ValueError("Incomplete JPEG markers")
    frame = data[start:end + 2]
    with Image.open(BytesIO(frame)) as image:
        image.load()
        if image.format != "JPEG" or image.size != tuple(map(int, size.split("x"))):
            raise ValueError(f"Unexpected image {image.format} {image.size}")
    return frame


def tone_block(control, level):
    """Return mode, internal starting address and consecutive parameter bytes."""
    if level not in range(-2, 3):
        raise ValueError("Expected a level from -2 to 2")
    if control == "brightness":
        return 4, 9, [0x20 + level * 16, 0]
    if control == "saturation":
        return 2, 3, [0x48 + level * 16] * 2
    if control == "contrast":
        slope = [0x18, 0x20, 0x20, 0x24, 0x28][level + 2]
        return 4, 7, [0x20, slope, 0x20 - level * 10, 6]
    raise ValueError(control)


def dsp_plan(brightness=None, contrast=None, saturation=None):
    """None skips a block. Explicit zero retains the legacy CLI preset."""
    blocks = []
    mode = 0
    if contrast is not None:
        mode, start, data = tone_block("contrast", contrast)
        if brightness is not None:
            # Experimental offset composition. Preserve the contrast control byte.
            _, _, bright = tone_block("brightness", brightness)
            data[2] = max(0, min(255, data[2] + bright[0] - 0x20))
        blocks.append((start, data))
    elif brightness is not None:
        mode, start, data = tone_block("brightness", brightness)
        blocks.append((start, data))
    if saturation is not None:
        flag, start, data = tone_block("saturation", saturation)
        mode |= flag
        blocks.append((start, data))
    if not blocks:
        return []
    writes = [(0xFF, 0), (0x7C, 0), (0x7D, mode)]
    for start, data in blocks:
        writes.append((0x7C, start))
        writes.extend((0x7D, value) for value in data)
    return writes


def adjust(bus, control, level):
    if control != "default":
        for reg, value in dsp_plan(**{control: level}):
            bus.write_byte_data(ADDR, reg, value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", choices=["320x240", "640x480"], default="320x240")
    parser.add_argument("--check-auto", action="store_true")
    parser.add_argument("--settle", type=float, default=2, help="seconds after initialization")
    parser.add_argument("--count", type=int, default=1)
    parser.add_argument("--mhz", type=int, choices=[1, 2, 4], default=1)
    parser.add_argument("--control", choices=["default", "brightness", "contrast", "saturation"],
                        default="default")
    parser.add_argument("--level", type=int, choices=range(-2, 3), default=0)
    parser.add_argument("--tones", type=int, nargs=3, choices=range(-2, 3),
                        metavar=("BRIGHTNESS", "CONTRAST", "SATURATION"),
                        help="Experimental combined DSP levels. Zero skips a control.")
    args = parser.parse_args()
    if args.tones and args.control != "default":
        parser.error("Choose either --tones or --control")
    if args.count < 1 or args.settle < 0:
        parser.error("Use a positive count and nonnegative settling time")
    groups = tables(args.size)
    from smbus import SMBus

    directory = ROOT / "captures"
    directory.mkdir(exist_ok=True)
    with controller(args.mhz) as chip:
        bus = SMBus(1)
        try:
            initialize(chip, bus, groups, args.check_auto)
            if args.tones:
                writes = dsp_plan(*(level or None for level in args.tones))
                for reg, value in writes:
                    bus.write_byte_data(ADDR, reg, value)
                print("DSP=" + json.dumps(writes))
            else:
                adjust(bus, args.control, args.level)
            time.sleep(args.settle)
            for _ in range(args.count):
                frame = jpeg(capture(chip), args.size)
                path = directory / f"photo_{datetime.now():%Y-%m-%d_%H-%M-%S_%f}.jpg"
                with path.open("xb") as output:
                    output.write(frame)
                print(path, flush=True)
        finally:
            bus.close()


if __name__ == "__main__":
    main()
