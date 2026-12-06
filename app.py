# (c) 2026 KLAEFF Soft -- https://klaeff.com
# SPDX-License-Identifier: MIT

import os

import uvicorn
from starlette.applications import Starlette

from aha.connector import mcp as aha_mcp

# from jira.connector import mcp as jira_mcp  # uncomment when ready

HOST = os.environ.get("MCP_HOST", "127.0.0.1")
PORT = int(os.environ.get("MCP_PORT", "8081"))


def build_app() -> Starlette:
    routes = []
    routes.extend(aha_mcp.sse_app().routes)
    # routes.extend(jira_mcp.sse_app().routes)
    return Starlette(routes=routes)


def main() -> None:
    try:
        uvicorn.run(build_app(), host=HOST, port=PORT, log_level="info")
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
