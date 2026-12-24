# OV2640 register tables

From the repository root, fetch the exact [upstream revision](../UPSTREAM.md) used for this reconstruction.

```bash
git init arducam-source
git -C arducam-source fetch --depth 1 https://github.com/ArduCAM/Arduino.git 066a7ea1ccae4813e9a9b9d04e55f96bb8b4039e
git -C arducam-source checkout --detach FETCH_HEAD
git -C arducam-source rev-parse HEAD
python3 -m unittest discover -s tests
```

Check the printed hash against the fetch command. The offline tests use Pillow and the downloaded header. The original workspace was `~/Documents/work_dir`. Here paths are relative to the script directory, so the project can live elsewhere.

The parser reads `arducam-source/ArduCAM/ov2640_regs.h` as Latin-1 because some comments contain non-UTF-8 bytes. Each pair is a register address and value. Preserve order and repeated addresses. The pair `0xff, 0xff` ends an array. Other writes to `0xff` switch register banks.

1. `OV2640_JPEG_INIT` initializes the sensor.
2. `OV2640_YUV422` sets the input format for encoding.
3. `OV2640_JPEG` enables compression.
4. After the bank 1 register 0x15 write, `OV2640_320x240_JPEG` or `OV2640_640x480_JPEG` sets the image size.

Capture resets the controller and sensor, applies the tables, waits for automatic adjustments, clears the FIFO and starts a frame. After the completion flag it reads the buffer over SPI, extracts the JPEG markers and decodes the image with Pillow before saving.
