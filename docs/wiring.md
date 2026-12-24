# Wiring the B0067

Shut down the Pi and unplug power before changing wires. Find the PIN1 marking beside the Pi 400’s microSD slot. Count **physical header positions** from that end. GPIO numbers in the code use BCM numbering.

| Camera pin | Pi function | Physical pin | Wire in this build |
| --- | --- | --- | --- |
| VCC | 3.3 V | 1 | Black |
| GND | Ground | 6 | Green |
| SDA | GPIO2 / I²C data | 3 | Brown |
| SCL | GPIO3 / I²C clock | 5 | Red |
| CS | GPIO17 / manual chip select | 11 | Purple |
| MOSI | GPIO10 | 19 | White |
| MISO | GPIO9 | 21 | Orange |
| SCK | GPIO11 / SPI clock | 23 | Yellow |

Wire colours only identify this particular harness. Verify both ends by label. The black wire here is positive supply and the green wire is ground. Replace the loose female power socket before further tests.

For example, **physical pin 19** carries **GPIO10**, which serves as MOSI. Use the physical number to find the wire and the BCM number to identify the GPIO in Python.

## What the eight wires do

Two wires supply power, two configure the sensor over I²C and four control capture and transfer images over SPI.

| Label | Meaning | Function on the B0067 |
| --- | --- | --- |
| **VCC** | Positive supply | The Pi supplies 3.3 V to the camera. The C comes from *collector* in transistor circuits. |
| **GND** | Ground | Provides a shared voltage reference and a return path for current. |
| **SDA** | Serial Data | GPIO2 carries I²C commands from the Pi and responses from the sensor. |
| **SCL** | Serial Clock | GPIO3 supplies the I²C clock from the Pi. |
| **CS** | Chip Select | The Pi pulls GPIO17 low to select the ArduChip. |
| **MOSI** | Master Out, Slave In | GPIO10 carries SPI commands and data from the Pi to the camera. |
| **MISO** | Master In, Slave Out | GPIO9 carries SPI responses and image bytes from the camera to the Pi. |
| **SCK** | Serial Clock (SCLK) | GPIO11 supplies the SPI clock from the Pi. |

MOSI and MISO retain the traditional terms *master* and *slave*. In *controller* and *peripheral* terminology, the Pi is the SPI controller and the camera board is the peripheral.

## Why are there two clocks?

A data wire carries voltage levels representing bits. The clock tells the receiver when to sample each level, even when several consecutive bits have the same value. I²C and SPI operate independently, so each uses its own clock. Connect SCL to GPIO3 and SCK to GPIO11.

## Why does the camera use both buses?

- **I²C (SDA and SCL)** lets the Pi configure the OV2640 sensor’s resolution, exposure and JPEG settings. Reading the sensor ID `0x2642` at address `0x30` confirmed communication with the sensor.
- **SPI (CS, MOSI, MISO and SCK)** lets the Pi trigger capture on the ArduChip controller, check completion and read the buffered JPEG. The [SPI test](../camera_spi_test.py) writes `0x55` and `0xAA` to the controller’s test register and reads each value back.

If the [sensor ID check](installation.md) succeeds but the SPI test fails, check the four SPI wires first. The two tests reach different parts of the board.

## How Python controls chip select

The scripts open SPI bus 0, device 0 with `spi.no_cs = True`. This disables automatic chip selection. Leave CE0 and CE1 disconnected from this module.

The [shared controller code](../camera_spi_test.py) sets up `DigitalOutputDevice(17, initial_value=True)`. GPIO17 (physical pin 11) starts high, goes low for the entire transfer and returns high afterward. If you move CS to another free GPIO, update the BCM number in that call too.
