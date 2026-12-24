# Upstream sources

The reconstruction uses ArduCAM’s [Arduino repository at 066a7ea1ccae4813e9a9b9d04e55f96bb8b4039e](https://github.com/ArduCAM/Arduino/tree/066a7ea1ccae4813e9a9b9d04e55f96bb8b4039e/ArduCAM). The original Pi session did not record its revision.

- `ov2640_regs.h` supplies the sensor initialization and resolution data.
- `ArduCAM.cpp` documents JPEG setup order and sensor writes.
- `ArduCAM.h` defines controller registers, FIFO commands and status masks.

The upstream checkout stays outside version control. Preserve attribution and applicable licence terms if redistributing upstream files. [Fetch instructions](docs/register-tables.md)
