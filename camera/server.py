from contextlib import closing
from collections import deque
from datetime import datetime
from io import BytesIO
import json
from pathlib import Path
import secrets
import sqlite3
from threading import Lock
from time import monotonic

from flask import Flask, Response, abort, jsonify, render_template, request, send_file, session
from PIL import Image, UnidentifiedImageError
from werkzeug.security import check_password_hash

from advanced_capture import EFFECTS, ROOT, SIZES, WHITE, frame_bytes

LEVEL = [None, -2, -1, 0, 1, 2]
CHOICES = dict(size=SIZES, mhz=[1, 2, 4], settle=[i / 2 for i in range(21)],
               brightness=LEVEL, contrast=LEVEL, saturation=LEVEL,
               exposure=[None, *range(1, 1201)], gain=[None, *range(1, 33)],
               white=list(WHITE), quality=range(1, 64), effect=list(EFFECTS),
               mirror=[True, False], flip=[True, False])


def valid(settings):
    if not isinstance(settings, dict) or settings.keys() != CHOICES.keys():
        return False
    for key, value in settings.items():
        if isinstance(value, bool) != (key in ("mirror", "flip")):
            return False
        if isinstance(value, float) and key != "settle":
            return False
        if value not in CHOICES[key]:
            return False
    return settings["brightness"] is None or settings["contrast"] is None


def create_app(folder, password_hash, capture=frame_bytes):
    app = Flask(__name__)
    app.config.update(SECRET_KEY=secrets.token_hex(32), SESSION_COOKIE_SAMESITE="Strict",
                      MAX_CONTENT_LENGTH=16384, SESSION_COOKIE_NAME="b0067")
    lock = Lock()
    db = folder / ".gallery.sqlite"
    with closing(sqlite3.connect(db)) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS photos(name TEXT PRIMARY KEY, data TEXT)")

    @app.after_request
    def headers(response):
        response.headers.update({"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                                 "Content-Security-Policy": "default-src 'self'; img-src 'self' blob:; frame-ancestors 'none'; form-action 'self'; base-uri 'none'"})
        return response

    @app.before_request
    def authorize():
        if request.method != "GET" and request.headers.get("X-Camera") != "1":
            abort(403)
        if request.endpoint not in ("home", "static", "login") and not session.get("ok"):
            abort(401)

    @app.get("/")
    def home():
        return render_template("index.html", logged=session.get("ok"), whites=WHITE, effects=EFFECTS)

    attempts = deque()
    login_lock = Lock()

    @app.post("/login")
    def login():
        with login_lock:
            now = monotonic()
            while attempts and attempts[0] <= now - 60:
                attempts.popleft()
            if len(attempts) >= 10:
                return jsonify(error="Too many attempts. Try again in a minute."), 429
            if not check_password_hash(password_hash, request.form.get("password", "")):
                attempts.append(now)
                abort(401)
            attempts.clear()
        session.clear()
        session["ok"] = True
        return "", 204

    @app.post("/logout")
    def logout():
        session.clear()
        return "", 204

    @app.post("/api/<action>")
    def shoot(action):
        settings = request.get_json()
        if action not in ("preview", "capture") or not valid(settings):
            abort(400)
        if not lock.acquire(False):
            return jsonify(error="Camera busy. Wait for the current frame to finish."), 409
        try:
            if action == "preview":
                settings["size"] = "320x240"
            start = monotonic()
            data = capture(**settings)
            if action == "preview":
                return Response(data, mimetype="image/jpeg")
            name = datetime.now().strftime("web_%Y-%m-%d_%H-%M-%S_%f.jpg")
            info = dict(settings=settings, seconds=round(monotonic() - start, 2))
            with (folder / name).open("xb") as stream:
                stream.write(data)
            with closing(sqlite3.connect(db)) as conn, conn:
                conn.execute("INSERT INTO photos VALUES (?,?)", (name, json.dumps(info)))
            return jsonify(name=name)
        except Exception:
            app.logger.exception("Camera failure")
            return jsonify(error="Capture failed. Check wiring, register tables, disk space and the Pi log."), 503
        finally:
            lock.release()

    def photo(name):
        p = folder / name
        if (Path(name).name != name or name.startswith(".") or p.is_symlink()
                or p.suffix.lower() not in (".jpg", ".jpeg") or not p.is_file()):
            abort(404)
        return p

    @app.get("/photos")
    def gallery():
        with closing(sqlite3.connect(db)) as conn:
            meta = {n: json.loads(v) for n, v in conn.execute("SELECT name,data FROM photos")}
        for source in ("advanced.jsonl", "comparisons.jsonl"):
            path = folder / source
            if path.is_file():
                with path.open() as stream:
                    for line in stream:
                        try:
                            row = json.loads(line)
                            meta.setdefault(row["file"], {"settings": row.get("settings", row)})
                        except (ValueError, KeyError, TypeError):
                            continue
        rows = []
        for p in folder.iterdir():
            if p.is_symlink() or p.name.startswith(".") or p.suffix.lower() not in (".jpg", ".jpeg"):
                continue
            try:
                stat = p.stat()
                with Image.open(p) as im:
                    if im.format != "JPEG":
                        continue
                    size = f"{im.width}x{im.height}"
                rows.append(dict(name=p.name, size=size, bytes=stat.st_size,
                                 date=datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds"),
                                 **meta.get(p.name, {})))
            except (OSError, UnidentifiedImageError):
                continue
        return jsonify(sorted(rows, key=lambda row: row["date"], reverse=True))

    @app.get("/photo/<name>")
    def view(name):
        p = photo(name)
        if "thumb" in request.args:
            with Image.open(p) as im:
                im.draft("RGB", (320, 240))
                im.thumbnail((400, 300))
                buf = BytesIO()
                im.convert("RGB").save(buf, "JPEG", quality=83)
                return Response(buf.getvalue(), mimetype="image/jpeg")
        return send_file(p, mimetype="image/jpeg", as_attachment="download" in request.args)

    @app.delete("/photo/<name>")
    def remove(name):
        p = photo(name)
        trash = folder / ".trash"
        trash.mkdir(exist_ok=True)
        if (trash / name).exists():
            abort(409)
        p.rename(trash / name)
        return "", 204

    return app
