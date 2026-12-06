"""Run the local panel server."""

from __future__ import annotations

import uvicorn

from .app import create_app

HOST = "127.0.0.1"
PORT = 8765


def main() -> None:
    uvicorn.run(create_app(), host=HOST, port=PORT)


if __name__ == "__main__":
    main()
