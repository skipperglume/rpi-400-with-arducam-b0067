# Upstream sources

The reconstruction uses ArduCAM’s [Arduino repository at 066a7ea1ccae4813e9a9b9d04e55f96bb8b4039e](https://github.com/ArduCAM/Arduino/tree/066a7ea1ccae4813e9a9b9d04e55f96bb8b4039e/ArduCAM). The original Pi session did not record its revision.

- `ov2640_regs.h` supplies the sensor initialization and resolution data.
- `ArduCAM.cpp` documents JPEG setup order and sensor writes.
- `ArduCAM.h` defines controller registers, FIFO commands and status masks.

The upstream checkout stays outside version control. Preserve attribution and applicable licence terms if redistributing upstream files. [Fetch instructions](docs/register-tables.md)

## Advanced OV2640 controls

The [Espressif OV2640 driver](https://github.com/espressif/esp32-camera/blob/823cf9d4056e47a926a095d9f7a3a250a9ee99cd/sensors/ov2640.c), [register definitions](https://github.com/espressif/esp32-camera/blob/823cf9d4056e47a926a095d9f7a3a250a9ee99cd/sensors/private_include/ov2640_regs.h) and [settings](https://github.com/espressif/esp32-camera/blob/823cf9d4056e47a926a095d9f7a3a250a9ee99cd/sensors/private_include/ov2640_settings.h) document the sensor fields and presets used as references. No ESP32 installation is required.

The advanced helper reuses the ArduCAM tables, including OV2640_1600x1200_JPEG. It combines effect and tone enable bits, preserves unrelated sensor bits when setting orientation and exposure, and uses the sensor’s JPEG quantization scale (1–63). Combined settings, exposure limits and actual image quality need testing on the B0067.
