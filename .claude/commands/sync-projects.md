# /sync-projects - Refresh the CV project catalog from GitHub and Vercel

Rebuilds the auto-synced **Project catalog** block in `.claude/skills/job-application-assistant/01-candidate-profile.md`, which `/apply` uses to pick the projects that match each posting (see "Project selection per posting" in `05-cv-templates.md`).

## Step 1: Refresh the Vercel live links

Use the Vercel connector (`mcp__plugin_vercel_vercel__*` tools; load them with ToolSearch if deferred):

1. `list_teams`, then `list_projects` for each team (limit 100, follow pagination).
2. For each project, `list_project_domains` with `production: "true"`. Pick one URL per project: a verified custom domain (not `*.vercel.app`) if there is one, otherwise the non-redirecting `*.vercel.app` domain.
3. Read the current `documents/projects/vercel_projects.json` (if any) and keep each existing entry's `repo` mapping. Write the file back as a JSON list of `{"project", "url", "repo"}` objects: `repo` is the GitHub repo name when it differs from the Vercel project name (e.g. `blokklens` -> `blokk-lens`), omitted when they match.

If the Vercel connector is not available, keep the existing file and say so.

## Step 2: Run the sync

> **Windows:** run these tools as `python`, not `python3`. A python.org install ships no `python3`, so that name reaches the Microsoft Store alias, which either exits 49 with no output (#669) or starts a separate Store Python without the packages `pip` installed (such as pypdf). `.claude/settings.json` allows both spellings.

```bash
python3 tools/sync_projects.py --owner wasiiff --include Celvoid/arsenaldotchat --include moazamdotdev/shadway
```

It needs `gh` logged in. Repos listed in `documents/projects/sync_exclude.txt` are skipped; forks, archived repos and private repos without a live link are skipped automatically.

## Step 3: Report

Show the user:
- How many projects were written, and any **new** projects since the last sync.
- Unmatched Vercel sites the script printed: ask which repo each belongs to (or whether to exclude it), then update `vercel_projects.json` / `sync_exclude.txt` and re-run Step 2.
- Any project linked on the user's CVs (`documents/cv/*.tex`) whose repo is private (recruiters get a 404) or whose live link differs from the catalog.
- Repos with "No description on GitHub" that look CV-worthy: suggest adding a one-line description on GitHub (`gh repo edit <repo> --description "..."`, only with the user's OK), since that text is what `/apply` may quote.

Never edit inside the `GITHUB-SYNC` markers by hand; re-run the script instead.
