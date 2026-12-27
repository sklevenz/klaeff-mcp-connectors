# (c) 2026 KLAEFF Soft -- http://klaeff.com
# SPDX-License-Identifier: MIT

import json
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
# HTTP helpers
# ---------------------------------------------------------------------------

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


def _post(path: str, payload: dict) -> dict:
    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        f"{_base_url}{path}", data=body, headers=_headers(), method="POST"
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read()
        return json.loads(raw.decode()) if raw.strip() else {}


def _put(path: str, payload: dict) -> dict:
    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        f"{_base_url}{path}", data=body, headers=_headers(), method="PUT"
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read()
        return json.loads(raw.decode()) if raw.strip() else {}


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
      jql="project=CF AND status='In Progress'"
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
    Get full details of a Jira issue: summary, description, status, assignee,
    priority, labels, fix_versions, components, subtasks, and comments.
    """
    data = _get(
        f"/issue/{issue_key}?fields=summary,description,status,assignee,"
        "issuetype,priority,labels,comment,subtasks,parent,fixVersions,components"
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
        "comments": comments,
    }


@mcp.tool()
def list_transitions(issue_key: str) -> list[dict]:
    """
    List available workflow transitions for an issue.
    Returns id and name. Pass the id to transition_issue() to change status.
    """
    data = _get(f"/issue/{issue_key}/transitions")
    return [
        {"id": t["id"], "name": t["name"]}
        for t in data.get("transitions", [])
    ]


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
    labels: list of label strings.
    priority: "Highest", "High", "Medium", "Low", "Lowest".
    Returns key and URL of the created issue.
    """
    fields: dict = {
        "project": {"key": project_key},
        "summary": summary,
        "issuetype": {"name": issue_type},
    }
    if description:
        fields["description"] = description
    if assignee:
        fields["assignee"] = {"name": assignee}
    if labels:
        fields["labels"] = labels
    if priority:
        fields["priority"] = {"name": priority}

    result = _post("/issue", {"fields": fields})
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
    fields: dict = {}
    if summary:
        fields["summary"] = summary
    if description:
        fields["description"] = description
    if assignee:
        fields["assignee"] = {"name": assignee}
    if labels is not None:
        fields["labels"] = labels
    if priority:
        fields["priority"] = {"name": priority}

    _put(f"/issue/{issue_key}", {"fields": fields})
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
