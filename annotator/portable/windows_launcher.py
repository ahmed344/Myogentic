"""Entry point for the portable Windows release."""

import ctypes
import os
from pathlib import Path
import sys
import threading

import uvicorn

from backend.app import create_app
from backend.config import Settings, Source


PORT = 18765
URL = f"http://127.0.0.1:{PORT}"


class PortableServer(uvicorn.Server):
    async def startup(self, sockets=None):
        await super().startup(sockets)
        if not self.started:
            return
        print(f"Open {URL} in your browser.\n", flush=True)
        if "--no-browser" not in sys.argv:
            try:
                os.startfile(URL)
            except OSError:
                print("Open the address above to start reviewing.")
        print('To finish, wait for "All changes saved", close the browser tab,')
        print("then press Enter in this window before ejecting the drive.", flush=True)
        threading.Thread(target=self.wait_for_enter, daemon=True).start()

    def wait_for_enter(self):
        try:
            input()
        except (EOFError, OSError):
            return
        self.should_exit = True


def main():
    root = Path(sys.argv[0]).resolve().parent
    data = root / "Data"
    if not data.is_dir():
        raise FileNotFoundError("Place Start Myogentic.exe next to the Data folder on the drive.")
    ctypes.windll.kernel32.SetConsoleTitleW("Myogentic Annotator")
    print("Starting Myogentic and indexing slides on the drive...", flush=True)
    settings = Settings(root / "Reviews" / "annotations.sqlite3", (Source("hdd-raw", "Slides", data),))
    server = PortableServer(uvicorn.Config(create_app(settings), host="127.0.0.1", port=PORT,
                                           access_log=False, use_colors=False, ws="none"))
    server.run()
    if not server.started:
        raise RuntimeError("The annotator could not start. See the message above.")
