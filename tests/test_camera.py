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
