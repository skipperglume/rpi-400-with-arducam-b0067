from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from camera_capture import dsp_plan
import photo_presets as presets


class Presets(unittest.TestCase):
    def test_roundtrip(self):
        with TemporaryDirectory() as d, patch.object(presets, "PRESETS", Path(d)):
            values = dict(presets.DEFAULTS, brightness=2, contrast=1)
            presets.save("Desk +2", values)
            self.assertEqual(presets.load("Desk +2"), values)
            with self.assertRaises(FileExistsError):
                presets.save("Desk +2", presets.DEFAULTS)
            with self.assertRaises(ValueError):
                presets.save("../escape", values)
            with self.assertRaises(ValueError):
                presets.save("bad", dict(values, settle=11))

    def test_plan(self):
        self.assertEqual(dsp_plan(), [])
        self.assertEqual(dsp_plan(1, 1, 1), [
            (255, 0), (124, 0), (125, 6), (124, 7),
            (125, 32), (125, 36), (125, 38), (125, 6),
            (124, 3), (125, 88), (125, 88)])
        self.assertEqual(dsp_plan(-2, 2)[-2], (125, 0))
