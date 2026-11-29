"""Start or reopen the local portfolio preview."""

from http.client import HTTPConnection, HTTPException
import os
from pathlib import Path
import socket
import subprocess
import sys
from threading import Thread
from time import monotonic, sleep
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv"
HOST = "127.0.0.1"
PORT = 5000
ADDRESS = f"http://{HOST}:{PORT}"


def is_listening():
    try:
        with socket.create_connection((HOST, PORT), timeout=0.5):
            return True
    except OSError:
        return False


def is_portfolio_preview(preview_id):
    connection = HTTPConnection(HOST, PORT, timeout=0.5)
    try:
        connection.request("HEAD", "/")
        response = connection.getresponse()
        return response.status == 200 and response.getheader("X-Portfolio-Preview") == preview_id
    except (OSError, HTTPException):
        return False
    finally:
        connection.close()


def open_when_ready(preview_id):
    deadline = monotonic() + 20
    while monotonic() < deadline:
        if is_portfolio_preview(preview_id):
            if not webbrowser.open(ADDRESS):
                print(f"Open {ADDRESS} in your browser.", flush=True)
            return
        sleep(0.25)


def main():
    python = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if python.is_file() and Path(sys.prefix).resolve() != VENV.resolve():
        return subprocess.call([str(python), str(Path(__file__).resolve())], cwd=ROOT)

    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT / "src"))
    try:
        from portfolio import PREVIEW_ID, create_app
    except ModuleNotFoundError as error:
        if error.name != "flask":
            raise
        sys.exit("Flask is unavailable. Run python scripts/setup_pc.py first.")

    # Flask's debug reloader starts this script again in the serving process.
    reloader_child = os.environ.get("WERKZEUG_RUN_MAIN") == "true"
    if not reloader_child and is_listening():
        if not is_portfolio_preview(PREVIEW_ID):
            print(f"Port {PORT} is already in use. Free it and rerun the preview launcher.",
                  file=sys.stderr)
            return 1
        if not webbrowser.open(ADDRESS):
            print(f"The site is already running. Open {ADDRESS} in your browser.")
        return 0

    app = create_app()
    if not reloader_child:
        print(f"Starting the site at {ADDRESS}. Press Ctrl+C to stop it.", flush=True)
        Thread(target=open_when_ready, args=(PREVIEW_ID,), daemon=True).start()
    app.run(host=HOST, port=PORT, debug=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
