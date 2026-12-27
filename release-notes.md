## What's new

### Jira Connector (new)
- Full read/write connector at `/jira/sse`
- `list_projects`, `list_issue_types`, `search_issues` (JQL), `get_issue`
- `create_issue`, `update_issue`, `add_comment`, `transition_issue`
- 429 / Retry-After handling built in

### Cross-system Link Traversal (Aha! to Jira to Engineering)
- `list_epic_links` / `list_feature_links` -- Jira-Keys aus Aha!-Jira-Integration
- `get_issue_links` -- flache Link-Liste eines Jira-Issues
- `get_issue_tree` -- rekursive Traversierung bis Tiefe 3, cycle-safe

### Aha! Connector (v1.4.0)
- `list_epic_links` und `list_feature_links` ergaenzt

### CI
- Neuer `install`-Job: Package-Install + Import-Check beider Connectors
