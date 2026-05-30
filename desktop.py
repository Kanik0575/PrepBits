from __future__ import annotations

import threading
import time
import webbrowser

import uvicorn


def run_server() -> None:
    uvicorn.run("prepbits.app:app", host="127.0.0.1", port=8765, log_level="warning")


if __name__ == "__main__":
    thread = threading.Thread(target=run_server, daemon=True)
    thread.start()
    time.sleep(1.2)
    url = "http://127.0.0.1:8765"
    try:
        import webview

        webview.create_window("PrepBits", url, width=1320, height=860, min_size=(1024, 720))
        webview.start()
    except Exception:
        webbrowser.open(url)
        print(f"PrepBits is running at {url}")
        thread.join()

