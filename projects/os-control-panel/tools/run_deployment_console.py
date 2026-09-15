from __future__ import annotations

import argparse

import uvicorn


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the standalone AI Builder OS deployment console.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address; keep private unless separately approved.")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    uvicorn.run("deployment.api:app", host=args.host, port=args.port, access_log=False)


if __name__ == "__main__":
    main()
