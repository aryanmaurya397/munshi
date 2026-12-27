"""Run the whole app on this computer: python -m uvicorn api.local:app"""
from pathlib import Path

from fastapi.staticfiles import StaticFiles

env = Path(__file__).resolve().parent.parent / ".env"
if env.exists():
    import os
    for line in env.read_text().splitlines():
        k, eq, v = line.partition("=")
        if eq and v.strip() and not k.startswith("#"):
            os.environ.setdefault(k.strip(), v.strip())

from .index import app  # noqa: E402

app.mount("/", StaticFiles(directory=Path(__file__).resolve().parent.parent / "web" / "dist", html=True))
