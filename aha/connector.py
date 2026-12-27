# (c) 2026 KLAEFF Soft -- http://klaeff.com
# SPDX-License-Identifier: MIT

import json
import urllib.request

from mcp.server.fastmcp import FastMCP

from shared.config import require_env

_token = require_env("AHA_API_KEY")
_subdomain = require_env("AHA_SUBDOMAIN")
BASE_URL = f"https://{_subdomain}.aha.io/api/v1"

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
    req = urllib.request.Request(f"{BASE_URL}{path}", headers=_headers(), method="GET")
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode())


def _post(path: str, payload: dict) -> dict:
    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        f"{BASE_URL}{path}", data=body, headers=_headers(), method="POST"
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode())


def _put(path: str, payload: dict) -> dict:
    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        f"{BASE_URL}{path}", data=body, headers=_headers(), method="PUT"
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode())


def _ptbs_html(problem_to_be_solved: str, outcome: str) -> str:
    """Format Problem to be Solved and Outcome as Aha!-compatible HTML."""
    parts = []
    if problem_to_be_solved:
        parts.append(
            f"<p><strong>Problem to be Solved:</strong> {problem_to_be_solved}</p>"
        )
    if outcome:
        parts.append(f"<p><strong>Outcome:</strong> {outcome}</p>")
    return "".join(parts)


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
    results = []
    page = 1
    while True:
        data = _get(f"/products/{product_id}/releases?page={page}&per_page=50")
        batch = data.get("releases", [])
        if not batch:
            break
        results.extend(batch)
        page += 1
    return [
        {"id": r["id"], "name": r["name"], "release_date": r.get("release_date")}
        for r in results
    ]


@mcp.tool()
def list_epics(product_id: str) -> list[dict]:
    """List all epics for a product. Returns id, reference_num, name."""
    results = []
    page = 1
    while True:
        data = _get(f"/products/{product_id}/epics?page={page}&per_page=50")
        batch = data.get("epics", [])
        if not batch:
            break
        results.extend(batch)
        page += 1
    return [
        {"id": e["id"], "reference_num": e["reference_num"], "name": e["name"]}
        for e in results
    ]


def _description_text(raw) -> str:
    """Extract plain text from an Aha! description field (object or string)."""
    if isinstance(raw, dict):
        return raw.get("sanitized_body") or raw.get("body", "")
    return raw or ""


def _workflow_status(raw) -> str:
    """Extract workflow status name."""
    if isinstance(raw, dict):
        return raw.get("name", "")
    return raw or ""


def _comments(resource: str, resource_id: str) -> list[dict]:
    """Fetch comments for a resource (epics or features)."""
    data = _get(f"/{resource}/{resource_id}/comments")
    return [
        {
            "author": c.get("user", {}).get("name", ""),
            "body": _description_text(c.get("body", "")),
            "created_at": c.get("created_at", ""),
        }
        for c in data.get("comments", [])
    ]


@mcp.tool()
def get_epic(epic_id: str) -> dict:
    """Get full details of an Epic: description, workflow status, and comments."""
    epic = _get(f"/epics/{epic_id}")["epic"]
    return {
        "id": epic["id"],
        "reference_num": epic["reference_num"],
        "name": epic["name"],
        "description": _description_text(epic.get("description")),
        "workflow_status": _workflow_status(epic.get("workflow_status")),
        "url": epic.get("url", ""),
        "comments": _comments("epics", epic_id),
    }


@mcp.tool()
def list_features(release_id: str = "", epic_id: str = "") -> list[dict]:
    """
    List features for a release or epic (pass at least one).
    Returns id, reference_num, name, workflow_status.
    """
    path = (
        f"/epics/{epic_id}/features" if epic_id else f"/releases/{release_id}/features"
    )
    results = []
    page = 1
    while True:
        data = _get(f"{path}?page={page}&per_page=50")
        batch = data.get("features", [])
        if not batch:
            break
        results.extend(batch)
        page += 1
    return [
        {
            "id": f["id"],
            "reference_num": f["reference_num"],
            "name": f["name"],
            "workflow_status": _workflow_status(f.get("workflow_status")),
        }
        for f in results
    ]


@mcp.tool()
def get_feature(feature_id: str) -> dict:
    """Get full details of a Feature: description, workflow status, and comments."""
    feat = _get(f"/features/{feature_id}")["feature"]
    return {
        "id": feat["id"],
        "reference_num": feat["reference_num"],
        "name": feat["name"],
        "description": _description_text(feat.get("description")),
        "workflow_status": _workflow_status(feat.get("workflow_status")),
        "url": feat.get("url", ""),
        "comments": _comments("features", feature_id),
    }


@mcp.tool()
def list_initiatives(product_id: str) -> list[dict]:
    """
    List all initiatives for a product with pagination.
    Returns id, name, description, parent_initiative (id + name if present).
    """
    results = []
    page = 1
    while True:
        data = _get(f"/products/{product_id}/initiatives?page={page}&per_page=50")
        batch = data.get("initiatives", [])
        if not batch:
            break
        results.extend(batch)
        page += 1
    return [
        {
            "id": i["id"],
            "name": i["name"],
            "description": i.get("description", {}).get("body", "")
            if isinstance(i.get("description"), dict)
            else i.get("description", ""),
            "parent_initiative": {
                "id": i["parent_initiative"]["id"],
                "name": i["parent_initiative"]["name"],
            }
            if i.get("parent_initiative")
            else None,
        }
        for i in results
    ]


@mcp.tool()
def list_goals(product_id: str) -> list[dict]:
    """
    List all goals for a product with pagination.
    Returns id, name, description, success_metric.
    """
    results = []
    page = 1
    while True:
        data = _get(f"/products/{product_id}/goals?page={page}&per_page=50")
        batch = data.get("goals", [])
        if not batch:
            break
        results.extend(batch)
        page += 1
    return [
        {
            "id": g["id"],
            "name": g["name"],
            "description": g.get("description", {}).get("body", "")
            if isinstance(g.get("description"), dict)
            else g.get("description", ""),
            "effort": g.get("effort", ""),
        }
        for g in results
    ]


@mcp.tool()
def list_initiative_epics(initiative_id: str) -> list[dict]:
    """
    List all epics linked to an initiative.
    Returns id, reference_num, name, product_id.
    """
    results = []
    page = 1
    while True:
        data = _get(f"/initiatives/{initiative_id}/epics?page={page}&per_page=50")
        batch = data.get("epics", [])
        if not batch:
            break
        results.extend(batch)
        page += 1
    return [
        {
            "id": e["id"],
            "reference_num": e["reference_num"],
            "name": e["name"],
        }
        for e in results
    ]


@mcp.tool()
def add_initiative_to_epic(epic_id: str, initiative_id: str) -> dict:
    """Link an initiative to an existing Epic."""
    _post(f"/initiatives/{initiative_id}/epics", {"epic_id": epic_id})
    return {"epic_id": epic_id, "initiative_id": initiative_id, "status": "linked"}


@mcp.tool()
def create_epic(
    product_id: str,
    name: str,
    problem_to_be_solved: str = "",
    outcome: str = "",
    assigned_to_user: str = "",
) -> dict:
    """Create a new Epic in Aha! for the given product_id."""
    payload: dict = {
        "name": name,
        "description": _ptbs_html(problem_to_be_solved, outcome),
    }
    if assigned_to_user:
        payload["assigned_to_user"] = assigned_to_user
    epic = _post(f"/products/{product_id}/epics", {"epic": payload})["epic"]
    return {
        "id": epic["id"],
        "reference_num": epic["reference_num"],
        "name": epic["name"],
        "url": epic.get("url", ""),
    }


@mcp.tool()
def update_epic(
    epic_id: str,
    problem_to_be_solved: str = "",
    outcome: str = "",
    initiative_id: str = "",
    goal_id: str = "",
    assigned_to_user: str = "",
) -> dict:
    """
    Update an existing Epic. Set description, link to initiative or goal.
    Pass the internal Aha! id (not the reference_num) for each field.
    """
    payload: dict = {}
    description = _ptbs_html(problem_to_be_solved, outcome)
    if description:
        payload["description"] = description
    if initiative_id:
        payload["initiative"] = initiative_id
    if goal_id:
        payload["goals"] = [goal_id]
    if assigned_to_user:
        payload["assigned_to_user"] = assigned_to_user
    result = _put(f"/epics/{epic_id}", {"epic": payload})
    epic = result["epic"]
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
    problem_to_be_solved: str = "",
    outcome: str = "",
    epic_id: str = "",
    assigned_to_user: str = "",
) -> dict:
    """Create a new Feature in a release. Optionally link to an Epic via epic_id."""
    feature: dict = {
        "name": name,
        "description": _ptbs_html(problem_to_be_solved, outcome),
    }
    if epic_id:
        feature["epic"] = {"id": epic_id}
    if assigned_to_user:
        feature["assigned_to_user"] = assigned_to_user
    feat = _post(f"/releases/{release_id}/features", {"feature": feature})["feature"]
    return {
        "id": feat["id"],
        "reference_num": feat["reference_num"],
        "name": feat["name"],
        "url": feat.get("url", ""),
    }


@mcp.tool()
def add_comment_to_feature(feature_id: str, body: str) -> dict:
    """Add a comment to an existing Feature."""
    result = _post(f"/features/{feature_id}/comments", {"comment": {"body": body}})
    comment = result["comment"]
    return {"id": comment["id"], "body": comment["body"]}


@mcp.tool()
def update_feature(
    feature_id: str,
    name: str = "",
    problem_to_be_solved: str = "",
    outcome: str = "",
    epic_id: str = "",
    assigned_to_user: str = "",
) -> dict:
    """Update an existing Feature. Set name, description and/or link to an Epic."""
    payload: dict = {}
    if name:
        payload["name"] = name
    description = _ptbs_html(problem_to_be_solved, outcome)
    if description:
        payload["description"] = description
    if epic_id:
        payload["epic_id"] = epic_id
    if assigned_to_user:
        payload["assigned_to_user"] = assigned_to_user
    result = _put(f"/features/{feature_id}", {"feature": payload})
    feat = result["feature"]
    return {
        "id": feat["id"],
        "reference_num": feat["reference_num"],
        "name": feat["name"],
        "url": feat.get("url", ""),
    }


# ---------------------------------------------------------------------------
# Link tools (Aha! → Jira cross-system navigation)
# ---------------------------------------------------------------------------

def _jira_keys_from_integration_fields(fields: list) -> list[str]:
    """Extract Jira issue keys from Aha! integration_fields (native Jira integration)."""
    return [
        f["value"]
        for f in fields
        if f.get("service_name") == "jira" and f.get("name") == "id"
    ]


@mcp.tool()
def list_epic_links(epic_id: str) -> dict:
    """
    List all Jira issues linked to an Aha! Epic via the native Aha!-Jira integration.
    Returns the Jira issue keys — pass them to get_issue() or get_issue_tree()
    in the Jira connector to traverse the full engineering ticket tree.
    """
    epic = _get(f"/epics/{epic_id}")["epic"]
    jira_keys = _jira_keys_from_integration_fields(
        epic.get("integration_fields", [])
    )
    return {
        "epic_id": epic_id,
        "reference_num": epic.get("reference_num", ""),
        "name": epic.get("name", ""),
        "jira_keys": jira_keys,
    }


@mcp.tool()
def list_feature_links(feature_id: str) -> dict:
    """
    List all Jira issues linked to an Aha! Feature (and its requirements)
    via the native Aha!-Jira integration.
    Returns Jira keys at feature level and per-requirement — pass them to
    get_issue() or get_issue_tree() in the Jira connector.
    """
    feat = _get(f"/features/{feature_id}")["feature"]
    jira_keys = _jira_keys_from_integration_fields(
        feat.get("integration_fields", [])
    )
    requirements = [
        {
            "id": r["id"],
            "reference_num": r.get("reference_num", ""),
            "name": r.get("name", ""),
            "workflow_status": _workflow_status(r.get("workflow_status")),
            "jira_keys": _jira_keys_from_integration_fields(
                r.get("integration_fields", [])
            ),
        }
        for r in feat.get("requirements", [])
    ]
    return {
        "feature_id": feature_id,
        "reference_num": feat.get("reference_num", ""),
        "name": feat.get("name", ""),
        "jira_keys": jira_keys,
        "requirements": requirements,
    }
