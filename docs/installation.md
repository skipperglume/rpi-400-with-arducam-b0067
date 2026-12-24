# Install and check the camera

On Raspberry Pi OS Trixie run `sudo raspi-config`. Under **Interface Options** enable **SPI** and **I2C**, then run `sudo reboot`. After signing in again, use the system Python so it can import the APT packages.

```bash
sudo apt update
sudo apt install git python3-venv python3-spidev \
    python3-smbus python3-gpiozero python3-lgpio \
    python3-pil i2c-tools
git clone https://github.com/skipperglume/rpi-400-with-arducam-b0067.git
cd rpi-400-with-arducam-b0067
cat /etc/os-release
uname -m
ls /dev/spidev* /dev/i2c-1
id -nG
```

Expect Trixie, `aarch64` and SPI nodes `/dev/spidev0.0` and `/dev/spidev0.1`. These establish interface availability only. If permissions are missing, run `sudo usermod -aG spi,i2c,gpio "$USER"` and sign out and back in.

## Identify the sensor

With the camera connected and other bus users idle, probe only the expected address. Some unrelated I²C devices react badly to scans.

```bash
sudo i2cdetect -y 1 0x30 0x30
python3 - <<'PY'
from smbus import SMBus

bus = SMBus(1)
try:
    bus.write_byte_data(0x30, 0xFF, 0x01)
    high = bus.read_byte_data(0x30, 0x0A)
    low = bus.read_byte_data(0x30, 0x0B)
    print(f"Sensor ID: 0x{high:02X}{low:02X}")
finally:
    bus.close()
PY
```

Look for `30` and `Sensor ID: 0x2642`. The installed smbus version on the original Pi required explicit cleanup instead of `with SMBus(1)`.

## Check the SPI controller

Run `python3 camera_spi_test.py`. Expected results from the original setup follow.

```text
Wrote 0x55, read 0x55: PASS
Wrote 0xAA, read 0xAA: PASS
```

If either fails, [check wiring and permissions](troubleshooting.md). Otherwise [install the register tables](register-tables.md) before capture.
