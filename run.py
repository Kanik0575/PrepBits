from __future__ import annotations

import uvicorn

from prepbits.db import init_db


if __name__ == "__main__":
    init_db()
    uvicorn.run("prepbits.app:app", host="127.0.0.1", port=8765, reload=False)

