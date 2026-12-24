# Diagnose a failed or dark image

| Symptom | Next check |
| --- | --- |
| Missing SPI or I²C nodes | Recheck both interfaces in raspi-config and reboot. Check group membership after a fresh login. |
| No address 0x30 or intermittent I/O errors | Power down. Verify [VCC, ground, SDA and SCL](wiring.md). Moving the loose female power connector restored detection in this build. Replace that jumper. |
| Sensor ID correct but SPI fails | Check GPIO17, MOSI, MISO and SCK separately. Close other camera programs. Retest at 1 MHz in mode 0. |
| Missing header or table parse failure | Check the [checkout path and revision](register-tables.md). Keep Latin-1 decoding. |
| Timeout, bad FIFO length or incomplete JPEG | Restart at 320 × 240 with short secure leads. Check both buses and power before changing SPI speed. |
| Older photo disappears | The original script reused `photo.jpg`. The new script generates a microsecond timestamp for every frame under `captures/`. |

## Exposure and brightness

Start in bright, even light with the lens uncovered. Compare `python3 camera_capture.py --check-auto --settle 2` with a longer settling interval under identical lighting. Waiting lets the automatic controls settle. It does not set the shutter time.

The diagnostic reads COM8 (bank 1, register 0x13), checks bit 0 for automatic exposure and bit 2 for automatic gain, then restores the previous bank. Enabled flags alone cannot establish correct brightness. Manual exposure settings have not been verified.

## Repeated capture

From the project root start a notebook environment that can see the system camera packages.

```bash
python3 -m venv --system-site-packages ~/venvs/camera
~/venvs/camera/bin/pip install jupyterlab
~/venvs/camera/bin/jupyter lab
```

Open [stress_test.ipynb](../notebooks/stress_test.ipynb). Each trial starts a fresh process. For an endurance comparison run `python3 camera_capture.py --count 200` separately to initialize once. Check available disk space first. Compare 320 × 240 and 640 × 480, then test 1, 2 and 4 MHz with `--mhz`. Change one variable at a time, including lighting and Pi workload. These are proposed trials.
