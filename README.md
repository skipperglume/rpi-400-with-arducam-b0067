# Raspberry Pi 400 with Arducam Mini 2MP Plus (B0067)

Capture JPEGs from an OV2640 using eight jumper wires on the Pi 400’s 40-pin header. I²C configures the sensor and SPI reads the camera controller’s image buffer. This module uses neither a CSI ribbon nor `rpicam-hello`.

| Component | Project setup |
| --- | --- |
| Computer | Raspberry Pi 400 |
| OS | Raspberry Pi OS based on Debian 13 Trixie, 64-bit ARM (`aarch64`) |
| Camera | Arducam Mini 2MP Plus, B0067 |
| Sensor | OV2640, up to 1600 × 1200 |
| Capture modes here | 320 × 240 and 640 × 480, plus 1600 × 1200 in the advanced notebook |
| Interfaces | I²C bus 1 at `0x30`, SPI0 mode 0 at 1 MHz, manual CS on GPIO17 |

## Control the camera from your phone

The [local web app](camera/README.md) provides password-protected controls, low-resolution preview, full-resolution capture and a gallery with comparison and downloads. Complete the first photo steps below before launching the app. Use a trusted local network.

## First photo

1. **Disconnect power** and follow the [wiring table](docs/wiring.md). The black jumper in this build carries 3.3 V.
2. [Enable SPI and I²C, install dependencies and check the sensor ID](docs/installation.md).
3. [Fetch the OV2640 register tables](docs/register-tables.md). The scripts read them from the local checkout.
4. From the project root run the following commands, stopping if either SPI check fails.

```bash
python3 camera_spi_test.py
python3 camera_capture.py
python3 camera_capture.py --size 640x480 --check-auto
```

Each capture prints the path to a decoded, dimension-checked JPEG in `captures/`. Open the printed path with `xdg-open` on the desktop. Run only one camera program at a time.

## Compare photos in JupyterLab

After the first successful capture, run these commands from the repository root on the Pi.

```bash
python3 -m venv --system-site-packages ~/venvs/camera
~/venvs/camera/bin/python -m pip install jupyterlab ipywidgets
~/venvs/camera/bin/jupyter lab
```

Open [compare_photos.ipynb](compare_photos.ipynb) and run its code cell. Choose **brightness** at level 0, click **Take photo**, then try +1. Pick any two saved shots in the A and B menus. Images and settings stay under `captures/`.

The notebook also offers contrast, saturation, resolution, settling time and SPI speed. Each shot starts with a fresh sensor initialization. The experimental image controls follow the [upstream](UPSTREAM.md) OV2640 presets and still need physical testing. Each uses shared DSP registers, so choose one control per shot. The command-line equivalent is `python3 camera_capture.py --control brightness --level 1`.

### Advanced camera settings

Open [advanced_camera.ipynb](advanced_camera.ipynb) in the same JupyterLab environment and run the cell. Click **Take photo** to establish a reference. Adjust the settings and take another shot for a side-by-side comparison. The original notebook stays available for simpler experiments.

The advanced notebook adds full 1600 × 1200 capture, manual exposure and gain, white balance presets, JPEG compression quality, horizontal mirror, vertical flip and special colour effects. Select **Off** on brightness or contrast to unlock the other. The controls write to the camera before capture. The notebook saves requested settings under `captures/advanced.jsonl`. These features are experimental and await physical testing.

## Results and limits

The original Pi setup detected address `0x30` and sensor ID `0x2642`, passed both SPI patterns and saved a dark, low-resolution `photo.jpg`. A loose power jumper caused intermittent detection. These observations come from the original build. The Python files here reconstruct the procedure from project notes and still need a run on the camera.

See [troubleshooting and exposure](docs/troubleshooting.md), the [stress-test notebook](stress_test.ipynb) and [upstream sources](UPSTREAM.md). Higher SPI rates, sustained capture and manual exposure remain experiments.
