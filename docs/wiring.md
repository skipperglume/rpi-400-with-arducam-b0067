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

CS goes to physical pin 11 (GPIO17). Leave CE0 and CE1 disconnected from this module. The scripts use SPI bus 0, device 0 with hardware chip select disabled.
