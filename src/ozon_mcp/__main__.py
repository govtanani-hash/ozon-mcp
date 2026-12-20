
"""ozon-mcp remote HTTP entry point."""

from __future__ import annotations

import argparse
import hmac
import os
import sys

import uvicorn
from starlette.responses import JSONResponse

from ozon_mcp import __version__
from ozon_mcp.server import create_server


class BearerAuthMiddleware:
    """Protect the remote MCP endpoint with a bearer token."""

    def __init__(self, app, token: str):
        self.app = app
        self.expected = f"Bearer {token}".encode()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        supplied = headers.get(b"authorization", b"")

        if not hmac.compare_digest(supplied, self.expected):
            response = JSONResponse(
                {"error": "Unauthorized"},
                status_code=401,
            )
            await response(scope, receive, send)
            return

        await self.app(scope, receive, send)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ozon-mcp",
        description="Remote Ozon MCP server using Streamable HTTP.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"ozon-mcp {__version__}",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    parser = _build_parser()
    parser.parse_args(argv if argv is not None else sys.argv[1:])

    token = os.environ.get("MCP_API_KEY")
    if not token:
        raise RuntimeError("MCP_API_KEY environment variable is required")

    server = create_server()
    app = BearerAuthMiddleware(
        server.streamable_http_app(),
        token,
    )

    port = int(os.environ.get("PORT", "10000"))

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        log_level="info",
    )


if __name__ == "__main__":
    main()
