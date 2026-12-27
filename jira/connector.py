# (c) 2026 KLAEFF Soft -- http://klaeff.com
# SPDX-License-Identifier: MIT

import json
import urllib.request

from mcp.server.fastmcp import FastMCP

from shared.config import require_env

_token = require_env("JIRA_API_KEY")
_base_url = require_env("JIRA_URL").rstrip("/") + "/rest/api/2"

mcp = FastMCP(
    "klaeff-jira-connector",
    sse_path="/jira/sse",
    message_path="/jira/messages/",
)


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {_token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def _get(path: str) -> dict:
    req = urllib.request.Request(
        f"{_base_url}{path}", headers=_headers(), method="GET"
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode())


@mcp.tool()
def ping() -> str:
    """Test tool -- returns pong."""
    return "pong"


@mcp.tool()
def get_current_user() -> dict:
    """Return the authenticated Jira user. Use to verify the connection."""
    data = _get("/myself")
    return {
        "name": data.get("displayName", ""),
        "email": data.get("emailAddress", ""),
        "key": data.get("key", ""),
    }
