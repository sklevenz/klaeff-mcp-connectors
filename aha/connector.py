# (c) 2026 KLAEFF Soft -- https://klaeff.com
# SPDX-License-Identifier: MIT

import json
import urllib.request
from mcp.server.fastmcp import FastMCP
from shared.config import require_env

_token     = require_env("AHA_API_KEY")
_subdomain = require_env("AHA_SUBDOMAIN")
BASE_URL   = f"https://{_subdomain}.aha.io/api/v1"

mcp = FastMCP(
    "klaeff-aha-connector",
    sse_path="/aha/sse",
    message_path="/aha/messages/",
)


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {_token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def _get(path: str) -> dict:
    req = urllib.request.Request(
        f"{BASE_URL}{path}", headers=_headers(), method="GET"
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode())


def _post(path: str, payload: dict) -> dict:
    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        f"{BASE_URL}{path}", data=body, headers=_headers(), method="POST"
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode())


@mcp.tool()
def list_products() -> list[dict]:
    """List all Aha! products. Returns id, name, reference_prefix."""
    results = []
    page = 1
    while True:
        data = _get(f"/products?page={page}&per_page=50")
        batch = data.get("products", [])
        if not batch:
            break
        results.extend(batch)
        page += 1
    return [
        {"id": p["id"], "name": p["name"], "reference_prefix": p["reference_prefix"]}
        for p in results
    ]


@mcp.tool()
def list_releases(product_id: str) -> list[dict]:
    """List all releases for a product. Returns id, name, release_date."""
    data = _get(f"/products/{product_id}/releases")
    return [
        {"id": r["id"], "name": r["name"], "release_date": r.get("release_date")}
        for r in data.get("releases", [])
    ]


@mcp.tool()
def list_epics(product_id: str) -> list[dict]:
    """List all epics for a product. Returns id, reference_num, name."""
    data = _get(f"/products/{product_id}/epics")
    return [
        {"id": e["id"], "reference_num": e["reference_num"], "name": e["name"]}
        for e in data.get("epics", [])
    ]


@mcp.tool()
def create_epic(product_id: str, name: str, description: str = "") -> dict:
    """Create a new Epic in Aha! for the given product_id."""
    epic = _post(f"/products/{product_id}/epics", {
        "epic": {"name": name, "description": {"body": description}}
    })["epic"]
    return {
        "id": epic["id"],
        "reference_num": epic["reference_num"],
        "name": epic["name"],
        "url": epic.get("url", ""),
    }


@mcp.tool()
def create_feature(
    release_id: str,
    name: str,
    description: str = "",
    epic_id: str = "",
) -> dict:
    """Create a new Feature in a release. Optionally link to an Epic via epic_id."""
    feature: dict = {"name": name, "description": {"body": description}}
    if epic_id:
        feature["epic"] = {"id": epic_id}
    feat = _post(f"/releases/{release_id}/features", {"feature": feature})["feature"]
    return {
        "id": feat["id"],
        "reference_num": feat["reference_num"],
        "name": feat["name"],
        "url": feat.get("url", ""),
    }
