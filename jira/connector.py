# (c) 2026 KLAEFF Soft -- http://klaeff.com
# SPDX-License-Identifier: Apache-2.0

import json
import time
import urllib.error
import urllib.parse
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


# ---------------------------------------------------------------------------
# HTTP helpers (with 429 / Retry-After handling)
# ---------------------------------------------------------------------------


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {_token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def _get(path: str, _attempt: int = 0) -> dict:
    req = urllib.request.Request(f"{_base_url}{path}", headers=_headers(), method="GET")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        if e.code == 429 and _attempt < 4:
            wait = int(e.headers.get("Retry-After", "10"))
            time.sleep(wait)
            return _get(path, _attempt + 1)
        body = e.read().decode()[:300]
        raise RuntimeError(f"HTTP {e.code}: {body}") from e


def _post(path: str, payload: dict, _attempt: int = 0) -> dict:
    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        f"{_base_url}{path}", data=body, headers=_headers(), method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read()
            return json.loads(raw.decode()) if raw.strip() else {}
    except urllib.error.HTTPError as e:
        if e.code == 429 and _attempt < 4:
            wait = int(e.headers.get("Retry-After", "10"))
            time.sleep(wait)
            return _post(path, payload, _attempt + 1)
        body_txt = e.read().decode()[:300]
        raise RuntimeError(f"HTTP {e.code}: {body_txt}") from e


def _put(path: str, payload: dict, _attempt: int = 0) -> dict:
    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        f"{_base_url}{path}", data=body, headers=_headers(), method="PUT"
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read()
            return json.loads(raw.decode()) if raw.strip() else {}
    except urllib.error.HTTPError as e:
        if e.code == 429 and _attempt < 4:
            wait = int(e.headers.get("Retry-After", "10"))
            time.sleep(wait)
            return _put(path, payload, _attempt + 1)
        body_txt = e.read().decode()[:300]
        raise RuntimeError(f"HTTP {e.code}: {body_txt}") from e


# ---------------------------------------------------------------------------
# Read tools
# ---------------------------------------------------------------------------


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


@mcp.tool()
def list_projects() -> list[dict]:
    """List all Jira projects the user can see. Returns id, key, name, type."""
    results = []
    start = 0
    max_results = 50
    while True:
        data = _get(f"/project?startAt={start}&maxResults={max_results}")
        if isinstance(data, list):
            results.extend(data)
            break
        batch = data.get("values", [])
        results.extend(batch)
        if data.get("isLast", True) or len(batch) < max_results:
            break
        start += max_results
    return [
        {
            "id": p["id"],
            "key": p["key"],
            "name": p["name"],
            "type": p.get("projectTypeKey", ""),
        }
        for p in results
    ]


@mcp.tool()
def list_issue_types(project_key: str) -> list[dict]:
    """
    List all issue types available for a project.
    Returns id, name, description. Use name when calling create_issue().
    """
    data = _get(
        f"/issue/createmeta?projectKeys={project_key}&expand=projects.issuetypes"
    )
    projects = data.get("projects", [])
    if not projects:
        return []
    return [
        {
            "id": it["id"],
            "name": it["name"],
            "description": it.get("description", ""),
        }
        for it in projects[0].get("issuetypes", [])
    ]


@mcp.tool()
def search_issues(jql: str, max_results: int = 50) -> list[dict]:
    """
    Search for issues using JQL. Returns key, summary, status, assignee, issue_type.
    Examples:
      jql="project=CFRE AND status='In Progress'"
      jql="assignee=currentUser() ORDER BY updated DESC"
    """
    results = []
    start = 0
    page_size = min(max_results, 50)
    while True:
        encoded = urllib.parse.quote(jql)
        data = _get(
            f"/search?jql={encoded}&startAt={start}&maxResults={page_size}"
            "&fields=summary,status,assignee,issuetype,priority"
        )
        batch = data.get("issues", [])
        if not batch:
            break
        results.extend(batch)
        if len(results) >= max_results or start + page_size >= data.get("total", 0):
            break
        start += page_size
    return [
        {
            "key": i["key"],
            "summary": i["fields"].get("summary", ""),
            "status": i["fields"].get("status", {}).get("name", ""),
            "assignee": (i["fields"].get("assignee") or {}).get("displayName", ""),
            "issue_type": i["fields"].get("issuetype", {}).get("name", ""),
            "priority": (i["fields"].get("priority") or {}).get("name", ""),
        }
        for i in results[:max_results]
    ]


@mcp.tool()
def get_issue(issue_key: str) -> dict:
    """
    Get full details of a Jira issue including summary, description, status,
    assignee, priority, labels, fix_versions, components, subtasks, comments,
    and all linked issues (issuelinks).
    """
    data = _get(
        f"/issue/{issue_key}?fields=summary,description,status,assignee,"
        "issuetype,priority,labels,comment,subtasks,parent,fixVersions,components,issuelinks"
    )
    fields = data.get("fields", {})
    comments = [
        {
            "author": (c.get("author") or {}).get("displayName", ""),
            "body": c.get("body", ""),
            "created": c.get("created", ""),
        }
        for c in fields.get("comment", {}).get("comments", [])
    ]
    subtasks = [
        {
            "key": s["key"],
            "summary": s["fields"].get("summary", ""),
            "status": s["fields"].get("status", {}).get("name", ""),
        }
        for s in fields.get("subtasks", [])
    ]
    links = []
    for lnk in fields.get("issuelinks", []):
        lt = lnk.get("type", {})
        if "outwardIssue" in lnk:
            linked = lnk["outwardIssue"]
            label = lt.get("outward", lt.get("name", ""))
            direction = "outward"
        else:
            linked = lnk.get("inwardIssue", {})
            label = lt.get("inward", lt.get("name", ""))
            direction = "inward"
        links.append(
            {
                "type": lt.get("name", ""),
                "direction": direction,
                "label": label,
                "key": linked.get("key", ""),
                "summary": linked.get("fields", {}).get("summary", ""),
                "status": linked.get("fields", {}).get("status", {}).get("name", ""),
            }
        )
    return {
        "key": data["key"],
        "summary": fields.get("summary", ""),
        "description": fields.get("description", ""),
        "status": fields.get("status", {}).get("name", ""),
        "assignee": (fields.get("assignee") or {}).get("displayName", ""),
        "issue_type": fields.get("issuetype", {}).get("name", ""),
        "priority": (fields.get("priority") or {}).get("name", ""),
        "labels": fields.get("labels", []),
        "fix_versions": [v["name"] for v in fields.get("fixVersions", [])],
        "components": [c["name"] for c in fields.get("components", [])],
        "subtasks": subtasks,
        "links": links,
        "comments": comments,
    }


@mcp.tool()
def list_transitions(issue_key: str) -> list[dict]:
    """
    List available workflow transitions for an issue.
    Returns id and name. Pass the id to transition_issue() to change status.
    """
    data = _get(f"/issue/{issue_key}/transitions")
    return [{"id": t["id"], "name": t["name"]} for t in data.get("transitions", [])]


@mcp.tool()
def get_issue_links(issue_key: str) -> list[dict]:
    """
    Get all linked issues for a Jira issue with their link type and current status.
    Useful as a quick preview before calling get_issue_tree().
    """
    data = _get(f"/issue/{issue_key}?fields=issuelinks")
    result = []
    for lnk in data.get("fields", {}).get("issuelinks", []):
        lt = lnk.get("type", {})
        if "outwardIssue" in lnk:
            linked = lnk["outwardIssue"]
            label = lt.get("outward", lt.get("name", ""))
            direction = "outward"
        else:
            linked = lnk.get("inwardIssue", {})
            label = lt.get("inward", lt.get("name", ""))
            direction = "inward"
        result.append(
            {
                "type": lt.get("name", ""),
                "direction": direction,
                "label": label,
                "key": linked.get("key", ""),
                "summary": linked.get("fields", {}).get("summary", ""),
                "status": linked.get("fields", {}).get("status", {}).get("name", ""),
            }
        )
    return result


def _expand_issue(issue_key: str, depth: int, max_depth: int, visited: set) -> dict:
    """Recursive helper: fetch an issue and expand its links up to max_depth."""
    if issue_key in visited:
        return {
            "key": issue_key,
            "summary": "(already visited — cycle avoided)",
            "links": [],
        }
    visited.add(issue_key)

    data = _get(
        f"/issue/{issue_key}?fields=summary,status,assignee,issuetype,priority,issuelinks"
    )
    fields = data.get("fields", {})
    node: dict = {
        "key": data["key"],
        "summary": fields.get("summary", ""),
        "status": fields.get("status", {}).get("name", ""),
        "assignee": (fields.get("assignee") or {}).get("displayName", ""),
        "issue_type": fields.get("issuetype", {}).get("name", ""),
        "priority": (fields.get("priority") or {}).get("name", ""),
        "links": [],
    }

    if depth < max_depth:
        for lnk in fields.get("issuelinks", []):
            lt = lnk.get("type", {})
            if "outwardIssue" in lnk:
                linked_raw = lnk["outwardIssue"]
                label = lt.get("outward", lt.get("name", ""))
                direction = "outward"
            else:
                linked_raw = lnk.get("inwardIssue", {})
                label = lt.get("inward", lt.get("name", ""))
                direction = "inward"
            linked_key = linked_raw.get("key", "")
            if linked_key:
                child = _expand_issue(linked_key, depth + 1, max_depth, visited)
                node["links"].append(
                    {
                        "type": lt.get("name", ""),
                        "direction": direction,
                        "label": label,
                        **child,
                    }
                )

    return node


@mcp.tool()
def get_issue_tree(issue_key: str, max_depth: int = 2) -> dict:
    """
    Recursively fetch a Jira issue and all linked issues up to max_depth levels.
    max_depth=2 (default): root issue + direct links + their links.
    max_depth=3: one level deeper (recommended maximum).
    Cycle detection prevents infinite loops.
    429 responses are handled automatically via Retry-After.
    """
    return _expand_issue(issue_key, 0, max_depth, set())


# ---------------------------------------------------------------------------
# Write tools
# ---------------------------------------------------------------------------


@mcp.tool()
def create_issue(
    project_key: str,
    summary: str,
    issue_type: str = "Task",
    description: str = "",
    assignee: str = "",
    labels: list[str] | None = None,
    priority: str = "",
) -> dict:
    """
    Create a new Jira issue.
    issue_type: use the name from list_issue_types(), e.g. "Bug", "Story", "Task".
    assignee: Jira username (not display name).
    priority: "Highest", "High", "Medium", "Low", "Lowest".
    Returns key and URL of the created issue.
    """
    issue_fields: dict = {
        "project": {"key": project_key},
        "summary": summary,
        "issuetype": {"name": issue_type},
    }
    if description:
        issue_fields["description"] = description
    if assignee:
        issue_fields["assignee"] = {"name": assignee}
    if labels:
        issue_fields["labels"] = labels
    if priority:
        issue_fields["priority"] = {"name": priority}

    result = _post("/issue", {"fields": issue_fields})
    base = require_env("JIRA_URL").rstrip("/")
    return {
        "key": result.get("key", ""),
        "id": result.get("id", ""),
        "url": f"{base}/browse/{result.get('key', '')}",
    }


@mcp.tool()
def update_issue(
    issue_key: str,
    summary: str = "",
    description: str = "",
    assignee: str = "",
    labels: list[str] | None = None,
    priority: str = "",
) -> dict:
    """
    Update fields on an existing Jira issue. Only pass the fields you want to change.
    assignee: Jira username (not display name).
    """
    issue_fields: dict = {}
    if summary:
        issue_fields["summary"] = summary
    if description:
        issue_fields["description"] = description
    if assignee:
        issue_fields["assignee"] = {"name": assignee}
    if labels is not None:
        issue_fields["labels"] = labels
    if priority:
        issue_fields["priority"] = {"name": priority}

    _put(f"/issue/{issue_key}", {"fields": issue_fields})
    base = require_env("JIRA_URL").rstrip("/")
    return {
        "key": issue_key,
        "url": f"{base}/browse/{issue_key}",
        "status": "updated",
    }


@mcp.tool()
def add_comment(issue_key: str, body: str) -> dict:
    """Add a comment to an existing Jira issue."""
    result = _post(f"/issue/{issue_key}/comment", {"body": body})
    return {
        "id": result.get("id", ""),
        "body": result.get("body", ""),
        "author": (result.get("author") or {}).get("displayName", ""),
        "created": result.get("created", ""),
    }


@mcp.tool()
def transition_issue(issue_key: str, transition_id: str) -> dict:
    """
    Move an issue to a new workflow status.
    Use list_transitions(issue_key) first to get the available transition ids.
    """
    _post(
        f"/issue/{issue_key}/transitions",
        {"transition": {"id": transition_id}},
    )
    return {
        "key": issue_key,
        "transition_id": transition_id,
        "status": "transitioned",
    }
