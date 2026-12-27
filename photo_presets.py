"""Comparison notebook preset storage. Keep settings independent of widget state."""
import json
from pathlib import Path
import re

PRESETS = Path(__file__).resolve().parent / "presets"
DEFAULTS = dict(brightness=0, contrast=0, saturation=0, size="320x240", settle=2.0, mhz=1)


def validate(values):
    if not isinstance(values, dict) or values.keys() != DEFAULTS.keys():
        raise ValueError("Expected all six comparison settings")
    for key in ("brightness", "contrast", "saturation", "mhz"):
        allowed = (1, 2, 4) if key == "mhz" else range(-2, 3)
        if type(values[key]) is not int or values[key] not in allowed:
            raise ValueError(f"Invalid {key}")
    if values["size"] not in ("320x240", "640x480"):
        raise ValueError("Invalid size")
    if type(values["settle"]) not in (int, float) or values["settle"] not in [i/2 for i in range(21)]:
        raise ValueError("Invalid settling time")
    return values


def path_for(name):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9 _+-]{0,63}", name):
        raise ValueError("Start with a letter or digit. Use letters, digits, spaces, +, - or _.")
    path = PRESETS / (name + ".json")
    if path.is_symlink():
        raise ValueError("Use a regular JSON file")
    return path


def save(name, values):
    data = json.dumps(validate(values), indent=2)
    PRESETS.mkdir(exist_ok=True)
    with path_for(name).open("x", encoding="utf-8") as stream:
        stream.write(data + "\n")


def load(name):
    return validate(json.loads(path_for(name).read_text(encoding="utf-8")))
