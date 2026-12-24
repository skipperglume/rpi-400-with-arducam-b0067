import argparse
from getpass import getpass
import os
from pathlib import Path

from waitress import serve
from werkzeug.security import generate_password_hash

from camera.server import ROOT, create_app


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--password", action="store_true", help="Set a new camera password and exit")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    os.umask(0o077)
    folder = ROOT / "captures"
    folder.mkdir(exist_ok=True)
    key = Path.home() / ".config" / "b0067" / "password"
    key.parent.mkdir(parents=True, exist_ok=True)
    if args.password or not key.exists():
        password = getpass("New camera password (12+ characters): ")
        if len(password) < 12 or password != getpass("Repeat password: "):
            parser.error("Use matching passwords of at least 12 characters.")
        key.write_text(generate_password_hash(password))
        if args.password:
            return
    print(f"Camera listening on {args.host}:{args.port}", flush=True)
    serve(create_app(folder, key.read_text()), host=args.host, port=args.port,
          threads=4, max_request_body_size=16384)


if __name__ == "__main__":
    main()
