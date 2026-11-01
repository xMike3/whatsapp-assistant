"""Command line: `uv run assistant serve`."""

from __future__ import annotations

import argparse
import logging
import sys

import uvicorn

from assistant.config import load_settings
from assistant.webhook import create_app


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="assistant", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    serve = commands.add_parser("serve", help="Run the WhatsApp webhook server.")
    serve.add_argument("--host", help="Address to bind (default: from config/settings.yaml).")
    serve.add_argument("--port", type=int, help="Port (default: from config/settings.yaml).")

    args = parser.parse_args(argv)
    if args.command == "serve":
        return _serve(args.host, args.port)
    return 2


def _serve(host: str | None, port: int | None) -> int:
    settings = load_settings()
    missing = settings.missing_server_secrets()
    if missing:
        print(
            f"Missing in .env: {', '.join(missing)}. See .env.example and PLAN.md Phase 0.",
            file=sys.stderr,
        )
        return 1

    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    app = create_app(settings)
    # access_log=False: uvicorn's access log prints query strings, which would leak
    # hub.verify_token. The webhook logs its own lines without secrets or message text.
    uvicorn.run(app, host=host or settings.host, port=port or settings.port, access_log=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
