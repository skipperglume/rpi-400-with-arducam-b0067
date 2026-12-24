from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image
from werkzeug.security import generate_password_hash

from camera.server import create_app

OPTIONS = dict(size="640x480", mhz=1, settle=2, brightness=None, saturation=None,
               contrast=None, gain=None, exposure=None, quality=12, mirror=False,
               flip=False, white="Auto", effect="Normal")
HEADERS = {"X-Camera": "1"}


def sample(**options):
    buf = BytesIO()
    Image.new("RGB", tuple(map(int, options["size"].split("x"))), "teal").save(buf, "JPEG")
    return buf.getvalue()


class WebTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        app = create_app(self.folder, generate_password_hash("test"), sample)
        self.client = app.test_client()

    def login(self):
        result = self.client.post("/login", headers=HEADERS, data={"password": "test"})
        self.assertEqual(result.status_code, 204)

    def test_access(self):
        self.assertEqual(self.client.get("/photos").status_code, 401)
        self.assertEqual(self.client.post("/api/capture", headers=HEADERS).status_code, 401)
        self.login()
        self.assertEqual(self.client.post("/api/capture", json=OPTIONS).status_code, 403)
        (self.folder / "link.jpg").symlink_to(__file__)
        for name in ("link.jpg", ".gallery.sqlite", "advanced.jsonl"):
            self.assertEqual(self.client.get("/photo/" + name).status_code, 404)
        self.client.post("/logout", headers=HEADERS)
        self.assertEqual(self.client.get("/photos").status_code, 401)

    def test_capture(self):
        self.login()
        for bad in ({"mhz": 8}, {"gain": True}, {"gain": -1}, {"brightness": 1, "contrast": 2}):
            res = self.client.post("/api/capture", headers=HEADERS, json=OPTIONS | bad)
            self.assertEqual(res.status_code, 400)
        preview = self.client.post("/api/preview", headers=HEADERS, json=OPTIONS)
        self.assertEqual(Image.open(BytesIO(preview.data)).size, (320, 240))
        self.assertEqual(self.client.get("/photos").json, [])
        name = self.client.post("/api/capture", headers=HEADERS, json=OPTIONS).json["name"]
        self.assertEqual(self.client.get("/photos").json[0]["settings"], OPTIONS)
        url = "/photo/" + name
        with self.client.get(url + "?download") as original:
            self.assertEqual(original.data, sample(**OPTIONS))
        self.assertEqual(self.client.delete(url, headers=HEADERS).status_code, 204)
        self.assertTrue((self.folder / ".trash" / name).exists())

    def test_notebook(self):
        self.login()
        (self.folder / "old.jpg").write_bytes(sample(**OPTIONS))
        (self.folder / "advanced.jsonl").write_text('{"file":"old.jpg","settings":{"quality":7}}\n')
        self.assertEqual(self.client.get("/photos").json[0]["settings"]["quality"], 7)
