# How OV2640 tone settings interact

The Pi addresses the OV2640 at I²C address `0x30`. A write of `0x00` to register `0xFF` selects the DSP bank. Within that bank, register `0x7C` selects an internal parameter and consecutive writes to `0x7D` supply data starting there. The parameter numbers below describe the addressing pattern used by the [drivers](../UPSTREAM.md). They are not separate I²C devices or direct register addresses.

| Preset | 03 | 04 | 07 | 08 | 09 | 0A |
| --- | --- | --- | --- | --- | --- | --- |
| Saturation +1 | 58 | 58 | — | — | — | — |
| Brightness +1 | — | — | — | — | 30 | 00 |
| Contrast +1 | — | — | 20 | 24 | 16 | 06 |
| Experimental combination of all three | 58 | 58 | 20 | 24 | 26 | 06 |

All entries are hexadecimal. A dash means the preset leaves that slot alone. Brightness followed by contrast replaces both brightness bytes. Reversing the order keeps the first two contrast bytes but replaces its last two. The old notebook also reset the shared slider in Python before these writes ever happened.

## Experimental combination

The [comparison notebook](../compare_photos.ipynb) starts from fresh initialization per frame. A zero slider skips that control. A single nonzero adjustment reproduces the pinned ArduCAM sequence. The CLI's explicit single-control level 0 still writes its upstream preset.

For nonzero brightness and contrast, the notebook uses the contrast block as a starting point. At index 09 it adds the brightness difference from neutral (10 hex per step), clamps to 00–FF and keeps the contrast byte at 0A. For +1 and +1 this gives 16 + 10 = 26 in hex. Underflow can flatten differences at low settings. Index 00 selects tone processing (04), saturation (02), or their experimental combination (06).

This is a testable hypothesis about the shared parameters. Neither upstream preset establishes independent control of the two effects. The advanced notebook and web app retain their single-tone restriction.

## Check with real photos

1. Keep the camera, lighting and subject fixed. Include a shadow, a bright surface and fine texture.
2. Load Brightness +1 and capture a reference. Try contrast +1 and −1 without touching brightness. Repeat with Brightness +2.
3. Compare detail in shadows and bright areas. The average alone can hide clipped highlights. Automatic gain and exposure can vary between shots.
4. Save preferred settings under a new name. The six settings live in local JSON files under presets/. New personal files are ignored by Git. Back them up separately.

The comparison log records the requested settings and tone writes sent by the script. It does not measure sensor readback. A 100,000-byte JPEG needs at least 0.8 seconds at 1 MHz or 0.2 seconds at 4 MHz. Python's settling delay comes before capture and adds to that transfer time.
