# klaeff-mcp-connectors

[![Python](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![CI](https://github.com/sklevenz/klaeff-mcp-connectors/actions/workflows/ci.yml/badge.svg)](https://github.com/sklevenz/klaeff-mcp-connectors/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/sklevenz/klaeff-mcp-connectors)](https://github.com/sklevenz/klaeff-mcp-connectors/releases/latest)


MCP connectors for [Joule Work Desktop](https://www.sap.com/products/artificial-intelligence/joule.html),
built and maintained by **KLAEFF Soft** -- [klaeff.com](https://klaeff.com)

(c) 2026 KLAEFF Soft. Licensed under the [MIT License](LICENSE).

---

## Available Connectors

| Connector | Path | Description | Version |
|-----------|------|-------------|---------|
| [aha](./aha/) | `/aha/sse` | Create and manage Epics and Features in Aha! | v1.3.0 |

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

4. Activate the connector in a conversation via the connector picker.

---

## Aha! Connector Tools

### Read

| Tool | Parameters | Description |
|------|------------|-------------|
| `list_products` | -- | All products (paginated). Returns id, name, reference_prefix. |
| `list_releases` | `product_id` | All releases for a product. Returns id, name, release_date. |
| `list_epics` | `product_id` | All epics for a product. Returns id, reference_num, name. |
| `list_initiatives` | `product_id` | All initiatives (paginated). Returns id, name, description, parent_initiative. |
| `list_goals` | `product_id` | All goals (paginated). Returns id, name, description, effort. |
| `list_initiative_epics` | `initiative_id` | All epics linked to an initiative (paginated). |

### Write

| Tool | Parameters | Description |
|------|------------|-------------|
| `create_epic` | `product_id`, `name`, `problem_to_be_solved`*, `outcome`* | Create a new Epic. |
| `update_epic` | `epic_id`, `problem_to_be_solved`*, `outcome`*, `initiative_id`*, `goal_id`* | Update an Epic. |
| `add_initiative_to_epic` | `epic_id`, `initiative_id` | Link an initiative to an Epic. |
| `create_feature` | `release_id`, `name`, `problem_to_be_solved`*, `outcome`*, `epic_id`* | Create a new Feature. |
| `update_feature` | `feature_id`, `name`*, `problem_to_be_solved`*, `outcome`*, `epic_id`* | Update a Feature. |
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
      shared/
        __init__.py
        config.py       -- shared env loading
      app.py            -- combines all connectors, runs uvicorn
      pyproject.toml
      README.md
      LICENSE

---

*KLAEFF Soft -- [klaeff.com](https://klaeff.com)*
roject.toml`
2. Commit, tag, and push:

    ```bash
    git add -A
    git commit -m "release: x.y.z"
    git tag vx.y.z
    git push
    git push origin vx.y.z
    ```

3. Create the GitHub Release (updates the release badge):

    ```bash
    gh release create vx.y.z --title "vx.y.z" --notes "Short release notes"
    ```

---

*KLAEFF Soft -- [klaeff.com](https://klaeff.com)*
ared env loading
      app.py            -- combines all connectors, runs uvicorn
      pyproject.toml
      README.md
      LICENSE

---

*KLAEFF Soft -- [klaeff.com](https://klaeff.com)*
`bash
    gh release create vx.y.z --title "vx.y.z" --notes "Short release notes"
    ```

---

*KLAEFF Soft -- [klaeff.com](https://klaeff.com)*
ared env loading
      app.py            -- combines all connectors, runs uvicorn
      pyproject.toml
      README.md
      LICENSE

---

*KLAEFF Soft -- [klaeff.com](https://klaeff.com)*
