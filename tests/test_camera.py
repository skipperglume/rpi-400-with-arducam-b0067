import unittest
from io import BytesIO
from unittest.mock import Mock, patch

from PIL import Image
from camera_capture import capture, jpeg, tables
from camera_spi_test import Controller


class CameraTests(unittest.TestCase):
    def test_pinned_tables(self):
        for size, count in (("320x240", 39), ("640x480", 40)):
            groups = tables(size)
            self.assertEqual(list(map(len, groups)), [190, 9, 8, count])
            self.assertNotIn((255, 255), sum(groups, []))

    def test_image(self):
        out = BytesIO()
        Image.new("RGB", (320, 240)).save(out, "JPEG")
        data = out.getvalue()
        self.assertEqual(jpeg(b"pad" + data + b"pad", "320x240"), data)
        for bad in (data[:-2], data[2:], b""):
            with self.assertRaises(ValueError):
                jpeg(bad, "320x240")
        with self.assertRaises(ValueError):
            jpeg(data, "640x480")

    def test_fifo(self):
        chip = Mock()
        chip.read.side_effect = [8, 1, 16, 0]
        capture(chip)
        chip.transfer.assert_called_once_with([0x3C], 4097)

    def test_timeout(self):
        chip = Mock()
        chip.read.return_value = 0
        with patch("camera_capture.time.monotonic", side_effect=[0, 6]):
            with self.assertRaises(TimeoutError):
                capture(chip)

    def test_release_on_error(self):
        spi, cs = Mock(), Mock()
        spi.xfer2.side_effect = [[0], OSError()]
        with self.assertRaises(OSError):
            Controller(spi, cs).transfer([0x3C], 10)
        cs.on.assert_called_once()

    def test_presets_match_pinned_driver(self):
        import re
        from camera_capture import adjust, HEADER

        source = HEADER.with_name("ArduCAM.cpp").read_text(encoding="latin-1")
        bus = Mock()
        adjust(bus, "default", 0)
        bus.write_byte_data.assert_not_called()
        for control in ("brightness", "contrast", "saturation"):
            name = control.title()
            function = "Color_Saturation" if control == "saturation" else name
            body = source.split("void ArduCAM::OV2640_set_" + function + "(", 1)[1]
            for level in range(-2, 3):
                with self.subTest(control=control, level=level):
                    case = name + str(level).replace("-", "_")
                    block = body.split("case " + case + ":", 1)[1].split("break;", 1)[0]
                    pairs = re.findall(r"wrSensorReg8_8\((0x\w+),\s*(0x\w+)\)", block)
                    expected = [(0x30, int(a, 16), int(b, 16)) for a, b in pairs]
                    bus.reset_mock()
                    adjust(bus, control, level)
                    self.assertEqual([c.args for c in bus.write_byte_data.call_args_list], expected)
