"""
TruthLens Native Windows Desktop App (PyWebView + Edge WebView2 + FastAPI).
Starts the FastAPI engine automatically if not already running and opens TruthLens
in a dedicated standalone desktop window with no browser URL bar.
"""
import os
import sys
import threading
import time
import urllib.request
from pathlib import Path
import webview

DESKTOP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = DESKTOP_DIR.parent / "backend"
APP_URL = "http://127.0.0.1:8000"


def _is_backend_up() -> bool:
    try:
        with urllib.request.urlopen(f"{APP_URL}/health", timeout=1.2) as resp:
            return resp.status == 200
    except Exception:
        return False


def _start_embedded_backend() -> None:
    os.chdir(str(BACKEND_DIR))
    sys.path.insert(0, str(BACKEND_DIR))
    import uvicorn
    from app.main import app

    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")


def main() -> None:
    if not _is_backend_up():
        server_thread = threading.Thread(target=_start_embedded_backend, daemon=True)
        server_thread.start()
        for _ in range(40):
            if _is_backend_up():
                break
            time.sleep(0.5)

    webview.create_window(
        title="TruthLens – AI Digital Trust & Safety",
        url=APP_URL,
        width=1280,
        height=820,
        min_size=(390, 640),
        background_color="#080D19",
    )
    webview.start(private_mode=False)


if __name__ == "__main__":
    main()
