# klaeff-mcp-connectors

[![Python](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![CI](https://github.com/sklevenz/klaeff-mcp-connectors/actions/workflows/ci.yml/badge.svg)](https://github.com/sklevenz/klaeff-mcp-connectors/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/sklevenz/klaeff-mcp-connectors)](https://github.com/sklevenz/klaeff-mcp-connectors/releases/latest)


MCP connectors for [Joule Work Desktop](https://www.sap.com/products/artificial-intelligence/joule.html),
built and maintained by **KLAEFF Soft** -- [klaeff.com](http://klaeff.com)

(c) 2026 KLAEFF Soft. Licensed under the [MIT License](LICENSE).

---

## Available Connectors

| Connector | Path | Description | Version |
|-----------|------|-------------|---------|
| [aha](./aha/) | `/aha/sse` | Create and manage Epics and Features in Aha! | v1.5.1 |
| [jira](./jira/) | `/jira/sse` | Read and write Jira issues, traverse linked tickets | v1.5.1 |

---

## Environment Setup

### Prerequisites

- Python 3.10+ (tested with 3.15 / Homebrew)
- [uv](https://docs.astral.sh/uv/) -- `brew install uv`
- [Joule Work Desktop](https://www.sap.com/products/artificial-intelligence/joule.html)

### Install

    git clone https://github.com/sklevenz/klaeff-mcp-connectors.git
    cd klaeff-mcp-connectors
    uv venv
    source .venv/bin/activate
    uv pip install -e .

### Environment Variables

Set in your shell (`~/.zshrc`) or in a `.env` file in the project root:

| Variable | Required | Description |
|----------|----------|-------------|
| `AHA_API_KEY` | yes | Aha! API token -- Settings > Personal > Developer API |
| `AHA_SUBDOMAIN` | yes | Your Aha! subdomain, e.g. `mycompany` from `mycompany.aha.io` |
| `JIRA_URL` | yes | Base URL of your Jira instance, e.g. `https://jira.tools.sap` |
| `JIRA_API_KEY` | yes | Jira Personal Access Token (PAT) |
| `MCP_PORT` | no | Server port (default: `8081`) |
| `MCP_HOST` | no | Server host (default: `127.0.0.1`) |

### Shell Alias

Add to `~/.zshrc`:

    alias klaeff-mcp='source ~/dev/github.com/sklevenz/klaeff-mcp-connectors/.venv/bin/activate && klaeff-mcp'

---

## Running the Server

    klaeff-mcp
    # INFO: Uvicorn running on http://127.0.0.1:8081

Stop with Ctrl+C.

---

## Registering in Joule Work Desktop

1. Navigation Rail -> Extensions (database icon) -> **Connectors** tab
2. **+ New** -> **Add Connector**
3. Add each connector:

| Name | URL |
|------|-----|
| Aha! | `http://127.0.0.1:8081/aha/sse` |
| Jira | `http://127.0.0.1:8081/jira/sse` |

4. Activate the connector in a conversation via the connector picker.

---

## Aha! Connector Tools

### Read

| Tool | Parameters | Description |
|------|------------|-------------|
| `list_products` | -- | All products (paginated). Returns id, name, reference_prefix. |
| `list_releases` | `product_id` | All releases for a product. Returns id, name, release_date. |
| `list_epics` | `product_id` | All epics for a product. Returns id, reference_num, name. |
| `get_epic` | `epic_id` | Full Epic details: description, workflow status, comments. |
| `list_features` | `release_id`* or `epic_id`* | All features for a release or epic (paginated). Returns id, reference_num, name, workflow_status. |
| `get_feature` | `feature_id` | Full Feature details: description, workflow status, comments. |
| `list_initiatives` | `product_id` | All initiatives (paginated). Returns id, name, description, parent_initiative. |
| `list_goals` | `product_id` | All goals (paginated). Returns id, name, description, effort. |
| `list_initiative_epics` | `initiative_id` | All epics linked to an initiative (paginated). |

### Links (Aha! → Jira)

| Tool | Parameters | Description |
|------|------------|-------------|
| `list_epic_links` | `epic_id` | Jira issue keys linked to an Epic via the native Aha!-Jira integration. |
| `list_feature_links` | `feature_id` | Jira issue keys linked to a Feature, plus per-requirement Jira keys. |

### Write

| Tool | Parameters | Description |
|------|------------|-------------|
| `create_epic` | `product_id`, `name`, `problem_to_be_solved`*, `outcome`*, `assigned_to_user`* | Create a new Epic. |
| `update_epic` | `epic_id`, `problem_to_be_solved`*, `outcome`*, `initiative_id`*, `goal_id`*, `assigned_to_user`* | Update an Epic. |
| `add_initiative_to_epic` | `epic_id`, `initiative_id` | Link an initiative to an Epic. |
| `create_feature` | `release_id`, `name`, `problem_to_be_solved`*, `outcome`*, `epic_id`*, `assigned_to_user`* | Create a new Feature. |
| `update_feature` | `feature_id`, `name`*, `problem_to_be_solved`*, `outcome`*, `epic_id`*, `assigned_to_user`* | Update a Feature. |
| `add_comment_to_feature` | `feature_id`, `body` | Add a comment to a Feature. |

*optional

### Example Prompts

    List my Aha! products
    Show all initiatives for Cloud Foundry Runtime
    List epics linked to initiative <id>
    Create an epic "Mobile Offline Support" in BTP Cloud Core
    Create a feature "Sync on poor network" in release Q3 2026, link to epic BFP-E-5
    Update epic <id> with problem and outcome text
    Add a comment to feature <id>
    Show the Jira tickets linked to Aha! epic <id>

---

## Jira Connector Tools

### Read

| Tool | Parameters | Description |
|------|------------|-------------|
| `ping` | -- | Returns `pong`. Use to verify connectivity. |
| `get_current_user` | -- | Authenticated Jira user (name, email, key). |
| `list_projects` | -- | All projects visible to the user (id, key, name, type). |
| `list_issue_types` | `project_key` | Issue types available for a project. Use before `create_issue`. |
| `search_issues` | `jql`, `max_results`* | JQL search. Returns key, summary, status, assignee, priority. |
| `get_issue` | `issue_key` | Full issue details: description, status, assignee, labels, subtasks, links, comments. |
| `get_issue_links` | `issue_key` | Flat list of all linked issues with link type and direction. |
| `get_issue_tree` | `issue_key`, `max_depth`* | Recursive link traversal (default depth 2, max 3). Cycle-safe. |
| `list_transitions` | `issue_key` | Available workflow transitions. Use before `transition_issue`. |

### Write

| Tool | Parameters | Description |
|------|------------|-------------|
| `create_issue` | `project_key`, `summary`, `issue_type`*, `description`*, `assignee`*, `labels`*, `priority`* | Create a new issue. |
| `update_issue` | `issue_key`, `summary`*, `description`*, `assignee`*, `labels`*, `priority`* | Update fields on an existing issue. |
| `add_comment` | `issue_key`, `body` | Add a comment to an issue. |
| `transition_issue` | `issue_key`, `transition_id` | Move an issue to a new workflow status. |

*optional

> **429 handling:** All tools automatically respect the `Retry-After` header on rate-limit responses (up to 4 retries).

### Cross-system Traversal (Aha! → Jira → Engineering)

Typical workflow with both connectors active:

    list_epic_links(<aha_epic_id>)         → ["CFRE-123"]
    get_issue_tree("CFRE-123", max_depth=2) → CFRE-123
                                                ├─ implements → BTPCP-456
                                                │     └─ blocks → BTPCP-789
                                                └─ relates to → CF-101

### Example Prompts

    List all Jira projects
    Search for open issues in project CFRE
    Show full details of CFRE-123
    What tickets are linked to CFRE-123?
    Show the full engineering ticket tree for CFRE-123
    Create a Story "Add rate limiting" in project BTPCP
    Transition CFRE-123 to "In Review"
    Add a comment to CF-456

---

## Adding a New Connector

1. Create `<name>/` directory with `__init__.py` and `connector.py`
2. Use `aha/connector.py` as template -- set unique `sse_path` and `message_path`
3. Add to `app.py`:

       from <name>.connector import mcp as <name>_mcp
       routes.extend(<name>_mcp.sse_app().routes)

4. Add env vars to `.env` / `~/.zshrc` and document here
5. Run `uv pip install -e .` and restart

---

## Project Structure

    klaeff-mcp-connectors/
      aha/
        __init__.py
        connector.py    -- FastMCP instance + Aha! tools
      jira/
        __init__.py
        connector.py    -- FastMCP instance + Jira tools
      shared/
        __init__.py
        config.py       -- shared env loading
      app.py            -- combines all connectors, runs uvicorn
      pyproject.toml
      README.md
      LICENSE

---

## Creating a Release

1. Bump the version in `pyproject.toml` and in the connectors table above
2. Commit, tag, and push:

        git add -A
        git commit -m "release: x.y.z"
        git tag vx.y.z
        git push
        git push origin vx.y.z

3. Create the GitHub Release (updates the release badge):

        gh release create vx.y.z --title "vx.y.z" --notes "Short release notes"

---

*KLAEFF Soft -- [klaeff.com](http://klaeff.com)*
