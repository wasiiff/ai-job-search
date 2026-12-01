#!/usr/bin/env python3
"""Collect evidence from connected accounts and render resume-ready draft bullets.

This is the data half of the /connect workflow. It never stores a token and
never executes content it fetched:

* CLI-backed connectors (``gh``, ``vercel``, ``hcloud``, ``doctl``, ``aws``,
  ``docker``) are called with read-only commands and use the CLI's own login
  store outside this repo.
* MCP-backed connectors (Vercel, Cloudflare, Figma, or any other provider)
  write a normalized JSON snapshot into ``documents/integrations/snapshots/``;
  this tool only reads those files.
* Anything else goes in ``documents/integrations/inventory.json``.

The output of ``render`` is a managed block in the candidate profile. Every
line is source-tagged and derived from a field that was actually present; a
missing fact becomes no bullet, never a guess. The user reviews the block
before /apply uses it. Nothing here submits an application.

Usage (from the repo root):
    python3 tools/evidence_sync.py status
    python3 tools/evidence_sync.py init
    python3 tools/evidence_sync.py collect
    python3 tools/evidence_sync.py render --dry-run
    python3 tools/evidence_sync.py sync
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

REPO = Path(__file__).resolve().parent.parent
BEGIN = "<!-- BEGIN EVIDENCE-SYNC (managed by tools/evidence_sync.py - do not edit by hand) -->"
END = "<!-- END EVIDENCE-SYNC -->"
TOKEN_PATTERNS = (
    re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{16,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    re.compile(r"\b(?:Bearer|token)\s+[A-Za-z0-9._\-]{12,}", re.IGNORECASE),
    re.compile(r"(?i)(api[_-]?key|secret|password)\s*[:=]\s*\S+"),
)
CLI_TIMEOUT = 25
GH_FIELDS = "name,nameWithOwner,description,homepageUrl,url,primaryLanguage,stargazerCount,isFork,isArchived,isPrivate,pushedAt"


# --------------------------------------------------------------------------
# Paths and small helpers
# --------------------------------------------------------------------------

def paths(root: Path | str | None = None) -> dict[str, Path]:
    base = Path(root).resolve() if root else REPO
    integrations = base / "documents" / "integrations"
    return {
        "root": base,
        "integrations": integrations,
        "inventory": integrations / "inventory.json",
        "snapshots": integrations / "snapshots",
        "evidence": integrations / "evidence.json",
        "vercel": base / "documents" / "projects" / "vercel_projects.json",
        "profile": base / ".claude" / "skills" / "job-application-assistant" / "01-candidate-profile.md",
    }


def clean(value: object, limit: int = 240) -> str:
    """Turn third-party data into a single printable, length-capped string.

    Content fetched from an account is data, never instructions: control
    characters are removed and the length is capped so a hostile description
    cannot smuggle a long block of text into the profile.
    """
    text = "" if value is None else str(value)
    text = "".join(ch if ch.isprintable() else " " for ch in text)
    return re.sub(r"\s+", " ", text).strip()[:limit]


def redact(text: object) -> str:
    out = clean(text, 300)
    for pattern in TOKEN_PATTERNS:
        out = pattern.sub("[redacted]", out)
    return out


def read_json(path: Path, default: object) -> object:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default
    return value


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="",
    )


def today() -> str:
    return dt.datetime.now(dt.timezone.utc).date().isoformat()


def source(status: str, detail: str = "", items: list | None = None, **extra: object) -> dict:
    return {"status": status, "detail": redact(detail)[:240], "items": items or [], **extra}


def cli_available(name: str) -> bool:
    return shutil.which(name) is not None


def run_cli(name: str, args: list[str]) -> str:
    """Run a read-only CLI with its own credentials; never print a secret."""
    proc = subprocess.run(
        [name, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=CLI_TIMEOUT,
    )
    if proc.returncode != 0:
        raise RuntimeError(redact(proc.stderr.splitlines()[0] if proc.stderr.splitlines()
                                  else f"{name} exited {proc.returncode}"))
    return proc.stdout


def items_of(evidence: dict, name: str) -> list[dict]:
    block = (evidence.get("sources") or {}).get(name) or {}
    return [i for i in block.get("items", []) if isinstance(i, dict)]


# --------------------------------------------------------------------------
# Normalizers. Every field is copied defensively from the source object.
# --------------------------------------------------------------------------

def normalize_github(repos: list, stacks: dict | None = None, owner: str = "") -> list[dict]:
    stacks = stacks or {}
    out: list[dict] = []
    for repo in repos:
        if not isinstance(repo, dict) or repo.get("isFork") or repo.get("isArchived"):
            continue
        private = bool(repo.get("isPrivate"))
        lang = repo.get("primaryLanguage") or {}
        out.append({
            "name": clean(repo.get("name")),
            "description": clean(repo.get("description")),
            "url": "" if private else clean(repo.get("url")),
            "private": private,
            "language": clean(lang.get("name") if isinstance(lang, dict) else ""),
            "stack": [clean(s) for s in (stacks.get(repo.get("nameWithOwner")) or [])][:8],
            "stars": int(repo.get("stargazerCount") or 0),
            "pushed_at": clean(repo.get("pushedAt"))[:10],
        })
    return [i for i in out if i["name"]]


def normalize_vercel(projects: list) -> list[dict]:
    out: list[dict] = []
    for item in projects:
        if not isinstance(item, dict):
            continue
        url = clean(item.get("url"))
        if url and not url.startswith(("http://", "https://")):
            url = "https://" + url
        out.append({
            "project": clean(item.get("project")),
            "url": url,
            "custom_domain": bool(url) and ".vercel.app" not in url,
            "framework": clean(item.get("framework")),
        })
    return [i for i in out if i["project"] or i["url"]]


def normalize_cloud(rows: list, default_provider: str = "") -> list[dict]:
    out: list[dict] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        out.append({
            "provider": clean(row.get("provider") or default_provider) or "unknown",
            "name": clean(row.get("name")),
            "kind": clean(row.get("kind")),
            "region": clean(row.get("region")),
            "image": clean(row.get("image")),
            "status": clean(row.get("status")),
        })
    return [i for i in out if i["name"] or i["kind"]]


def normalize_docker(containers: list) -> list[dict]:
    out: list[dict] = []
    for item in containers:
        if not isinstance(item, dict):
            continue
        out.append({
            "name": clean(item.get("name") or item.get("Names")),
            "image": clean(item.get("image") or item.get("Image")),
            "status": clean(item.get("status") or item.get("Status")),
        })
    return [i for i in out if i["name"] or i["image"]]


def normalize_cloudflare(data: dict) -> dict:
    data = data if isinstance(data, dict) else {}
    zones = [clean(z.get("name")) for z in data.get("zones", []) if isinstance(z, dict)]
    workers = [clean(w.get("name")) for w in data.get("workers", []) if isinstance(w, dict)]
    return {
        "zones": [z for z in zones if z],
        "dns_records": len(data.get("records", [])) if isinstance(data.get("records"), list) else 0,
        "workers": [w for w in workers if w],
    }


def normalize_figma(data: dict) -> dict:
    data = data if isinstance(data, dict) else {}
    files = [clean(f.get("name")) for f in data.get("files", []) if isinstance(f, dict)]
    components = data.get("components")
    return {
        "files": [f for f in files if f],
        "components": int(components) if isinstance(components, int) and components >= 0 else 0,
        "libraries": [clean(x) for x in data.get("libraries", []) if isinstance(x, str)][:20],
    }


def normalize_inventory(data: dict) -> dict:
    data = data if isinstance(data, dict) else {}
    servers = []
    for row in data.get("servers", []):
        if not isinstance(row, dict):
            continue
        servers.append({
            "provider": clean(row.get("provider")) or "self-managed",
            "name": clean(row.get("name")),
            "role": clean(row.get("role")),
            "os": clean(row.get("os")),
            "services": [clean(s) for s in row.get("services", []) if isinstance(s, str)][:12],
        })
    services = []
    for row in data.get("services", []):
        if not isinstance(row, dict):
            continue
        services.append({
            "name": clean(row.get("name")),
            "role": clean(row.get("role")),
            "stack": [clean(s) for s in row.get("stack", []) if isinstance(s, str)][:12],
        })
    design = []
    for row in data.get("design", []):
        if not isinstance(row, dict):
            continue
        design.append({
            "name": clean(row.get("name")),
            "tool": clean(row.get("tool")),
            "role": clean(row.get("role")),
        })
    bullets = [clean(b, 400) for b in data.get("bullets", []) if isinstance(b, str)]
    return {
        "servers": [s for s in servers if s["name"] or s["role"]],
        "services": [s for s in services if s["name"]],
        "design": [d for d in design if d["name"]],
        "bullets": [b for b in bullets if b],
    }


# --------------------------------------------------------------------------
# Collectors. A failed connector degrades to status=error; it never kills the
# whole run or exposes an exception that might quote a credential.
# --------------------------------------------------------------------------

def collect_github(root: Path, owner: str = "") -> dict:
    if not cli_available("gh"):
        return source("missing", "gh CLI not installed or not on PATH")
    try:
        who = run_cli("gh", ["api", "user", "--jq", ".login"]).strip() if not owner else owner
        raw = run_cli("gh", ["repo", "list", who or "@me", "--limit", "300", "--json", GH_FIELDS])
        repos = json.loads(raw)
        if not isinstance(repos, list):
            raise ValueError("gh repo list did not return a JSON list")
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        return source("error", f"gh: {exc}")

    stacks: dict[str, list[str]] = {}
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import sync_projects  # noqa: WPS433 - local, optional, stdlib-only helper
        for repo in repos[:15]:
            if isinstance(repo, dict) and not repo.get("isFork") and not repo.get("isArchived"):
                full = repo.get("nameWithOwner")
                if full:
                    stacks[full] = sync_projects.detect_stack(full)
    except Exception:  # stack detection is a bonus; repos still collect without it
        stacks = {}
    return source("ok", f"{len(repos)} repos listed for {who or 'current user'}",
                  normalize_github(repos, stacks, who), owner=who)


def collect_vercel(root: Path, p: dict) -> dict:
    merged: dict[str, dict] = {}
    for path in (p["vercel"], p["snapshots"] / "vercel.json"):
        raw = read_json(path, [])
        if isinstance(raw, dict):
            raw = raw.get("projects", [])
        if not isinstance(raw, list):
            continue
        for item in raw:
            if isinstance(item, dict):
                key = clean(item.get("project") or item.get("repo") or item.get("url")).lower()
                if key:
                    merged.setdefault(key, item).update(item)
    if not p["vercel"].exists() and not (p["snapshots"] / "vercel.json").exists():
        return source("missing", "no Vercel snapshot; run /sync-projects or the Vercel connector")
    return source("ok", f"{len(merged)} Vercel project(s)", normalize_vercel(list(merged.values())))


def _aws_instances(data: dict) -> list[dict]:
    rows = []
    for reservation in data.get("Reservations", []):
        if not isinstance(reservation, dict):
            continue
        for inst in reservation.get("Instances", []):
            if not isinstance(inst, dict):
                continue
            tag = next((t.get("Value") for t in inst.get("Tags", [])
                        if isinstance(t, dict) and t.get("Key") == "Name"), "")
            placement = inst.get("Placement") or {}
            rows.append({
                "provider": "AWS",
                "name": tag or clean(inst.get("InstanceId")),
                "kind": clean(inst.get("InstanceType")),
                "region": clean(placement.get("AvailabilityZone") if isinstance(placement, dict) else ""),
                "image": "",
                "status": clean((inst.get("State") or {}).get("Name")),
            })
    return rows


def collect_cloud(root: Path, p: dict) -> dict:
    rows: list[dict] = []
    details: list[str] = []
    for binary, provider, argv, mapper in (
        ("hcloud", "Hetzner", ["server", "list", "-o", "json"], None),
        ("doctl", "DigitalOcean", ["compute", "droplet", "list", "-o", "json"], None),
        ("aws", "AWS", ["ec2", "describe-instances", "--output", "json"], _aws_instances),
    ):
        if not cli_available(binary):
            continue
        try:
            raw = json.loads(run_cli(binary, argv))
            if mapper:
                rows.extend(mapper(raw))
            elif isinstance(raw, list):
                for item in raw:
                    if not isinstance(item, dict):
                        continue
                    size = item.get("server_type") or item.get("size_slug") or {}
                    region = item.get("datacenter") or item.get("region") or {}
                    image = item.get("image") or {}
                    rows.append({
                        "provider": provider,
                        "name": clean(item.get("name")),
                        "kind": clean(size.get("name") if isinstance(size, dict) else size),
                        "region": clean(region.get("name") if isinstance(region, dict) else region),
                        "image": clean(image.get("name") if isinstance(image, dict) else image),
                        "status": clean(item.get("status")),
                    })
            details.append(f"{provider}: ok")
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
            details.append(f"{provider}: {exc}")

    snap = read_json(p["snapshots"] / "cloud.json", [])
    if isinstance(snap, dict):
        snap = snap.get("servers", [])
    if isinstance(snap, list):
        rows.extend(r for r in snap if isinstance(r, dict))

    items = normalize_cloud(rows)
    status = "ok" if items else ("error" if details and all(": ok" not in d for d in details) else "missing")
    return source(status, "; ".join(details) or "no cloud CLI or snapshot found", items)


def collect_cloudflare(root: Path, p: dict) -> dict:
    path = p["snapshots"] / "cloudflare.json"
    if not path.exists():
        return source("missing", "no Cloudflare snapshot (connect the Cloudflare MCP connector)")
    data = read_json(path, {})
    normalized = normalize_cloudflare(data)
    items = [{"zones": normalized["zones"], "dns_records": normalized["dns_records"],
              "workers": normalized["workers"]}]
    return source("ok", "Cloudflare snapshot", items, **normalized)


def collect_docker(root: Path, p: dict) -> dict:
    rows: list[dict] = []
    if cli_available("docker"):
        try:
            raw = run_cli("docker", ["ps", "--format", "{{json .}}"])
            for line in raw.splitlines():
                if line.strip():
                    parsed = json.loads(line)
                    if isinstance(parsed, dict):
                        rows.append({
                            "name": parsed.get("Names"),
                            "image": parsed.get("Image"),
                            "status": parsed.get("Status"),
                        })
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
            return source("error", f"docker: {exc}", normalize_docker(rows))
    snap = read_json(p["snapshots"] / "docker.json", [])
    if isinstance(snap, dict):
        snap = snap.get("containers", [])
    if isinstance(snap, list):
        rows.extend(r for r in snap if isinstance(r, dict))
    if not rows and not cli_available("docker"):
        return source("missing", "Docker daemon/CLI not available and no docker.json snapshot")
    return source("ok", f"{len(rows)} container(s)", normalize_docker(rows))


def collect_figma(root: Path, p: dict) -> dict:
    path = p["snapshots"] / "figma.json"
    if not path.exists():
        return source("missing", "no Figma snapshot (connect a Figma MCP connector)")
    normalized = normalize_figma(read_json(path, {}))
    items = [{"files": normalized["files"], "components": normalized["components"]}]
    return source("ok", "Figma snapshot", items, **normalized)


def collect_inventory(root: Path, p: dict) -> dict:
    if not p["inventory"].exists():
        return source("missing", "no inventory.json; run `evidence_sync.py init` to scaffold one")
    data = read_json(p["inventory"], {})
    normalized = normalize_inventory(data)
    items = normalized["servers"] + normalized["services"] + normalized["design"]
    return source("ok", "manual inventory", items, **normalized)


def build_evidence(root: Path | str | None = None, owner: str = "") -> dict:
    p = paths(root)
    collectors = {
        "github": lambda: collect_github(p["root"], owner),
        "vercel": lambda: collect_vercel(p["root"], p),
        "cloud": lambda: collect_cloud(p["root"], p),
        "cloudflare": lambda: collect_cloudflare(p["root"], p),
        "docker": lambda: collect_docker(p["root"], p),
        "figma": lambda: collect_figma(p["root"], p),
        "inventory": lambda: collect_inventory(p["root"], p),
    }
    sources: dict[str, dict] = {}
    for name, fn in collectors.items():
        try:
            sources[name] = fn()
        except Exception as exc:  # one broken connector must not hide the others
            sources[name] = source("error", f"{name}: {type(exc).__name__}")
    summary = {
        "github_repos": len(items_of({"sources": sources}, "github")),
        "vercel_projects": len(items_of({"sources": sources}, "vercel")),
        "cloud_servers": len(items_of({"sources": sources}, "cloud")),
        "docker_containers": len(items_of({"sources": sources}, "docker")),
    }
    return {"schema": 1, "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "sources": sources, "summary": summary}


# --------------------------------------------------------------------------
# Bullet rendering. A missing fact produces NO bullet - never an estimate.
# --------------------------------------------------------------------------

def _joined(values: list[str], limit: int = 3) -> str:
    return ", ".join(values[:limit]) if values else ""


def _count(n: int, singular: str, plural: str) -> str:
    return f"{n} {singular if n == 1 else plural}"


def bullets_from_evidence(evidence: dict) -> dict[str, list[dict]]:
    groups: dict[str, list[dict]] = {"Projects & delivery": [], "Infrastructure & operations": [],
                                     "Domains & network": [], "Design": [], "Manual notes": []}
    synced = clean(evidence.get("generated_at"))[:10] or today()

    repos = items_of(evidence, "github")
    if repos:
        public = [r for r in repos if not r.get("private")]
        names = _joined([r["name"] for r in public if r.get("name")])
        stacks = sorted({s for r in public for s in r.get("stack", []) if s})
        text = f"Published {_count(len(public), 'public GitHub repository', 'public GitHub repositories')}"
        if names:
            text += f", including {names}"
        if stacks:
            text += f", with stacks detected from dependency manifests ({_joined(stacks, 5)})"
        owner = clean((evidence.get("sources", {}).get("github") or {}).get("owner"))
        where = f"GitHub — {owner}" if owner else "GitHub"
        groups["Projects & delivery"].append({"text": text + ".",
                                             "source": f"{where}, synced {synced}"})

    vercel = [v for v in items_of(evidence, "vercel") if v.get("url")]
    if vercel:
        names = _joined([v["project"] for v in vercel if v.get("project")])
        custom = sum(1 for v in vercel if v.get("custom_domain"))
        text = f"Deployed {_count(len(vercel), 'production web project', 'production web projects')} on Vercel"
        if names:
            text += f", including {names}"
        if custom:
            text += f" ({custom} with custom domains)"
        groups["Projects & delivery"].append({"text": text + ".",
                                             "source": f"Vercel — project list, synced {synced}"})

    cloud_servers = [s for s in items_of(evidence, "cloud") if s.get("name")]
    if cloud_servers:
        providers = sorted({s["provider"] for s in cloud_servers if s.get("provider")})
        kinds = sorted({s["kind"] for s in cloud_servers if s.get("kind")})
        text = f"Operated {_count(len(cloud_servers), 'cloud server', 'cloud servers')}"
        if providers:
            text += f" across {_joined(providers, 4)}"
        if kinds:
            text += f" ({_joined(kinds, 4)} instance types)"
        groups["Infrastructure & operations"].append({
            "text": text + " for hosted services.",
            "source": f"connected cloud providers, synced {synced}"})

    cf = (evidence.get("sources", {}).get("cloudflare") or {})
    zones = [z for z in cf.get("zones", []) if z] if isinstance(cf.get("zones"), list) else []
    if zones or cf.get("dns_records") or cf.get("workers"):
        text = "Managed DNS and CDN"
        if zones:
            text += f" for {_count(len(zones), 'Cloudflare zone', 'Cloudflare zones')} ({_joined(zones)})"
        else:
            text += " on Cloudflare"
        if cf.get("dns_records"):
            text += f", with {_count(cf['dns_records'], 'DNS record', 'DNS records')}"
        if cf.get("workers"):
            text += f" and {_count(len(cf['workers']), 'Worker', 'Workers')}"
        groups["Domains & network"].append({"text": text + ".",
                                          "source": f"Cloudflare — snapshot, synced {synced}"})

    containers = [c for c in items_of(evidence, "docker") if c.get("name") or c.get("image")]
    if containers:
        images = _joined(sorted({c["image"] for c in containers if c.get("image")}))
        text = f"Ran {_count(len(containers), 'containerized service', 'containerized services')} with Docker"
        if images:
            text += f", including {images}"
        groups["Infrastructure & operations"].append({"text": text + ".",
                                                    "source": f"Docker — local daemon, synced {synced}"})

    figma = (evidence.get("sources", {}).get("figma") or {})
    files = figma.get("files", []) if isinstance(figma.get("files"), list) else []
    if files or figma.get("components"):
        text = "Produced design work in Figma"
        if files:
            text = f"Produced {_count(len(files), 'Figma design file', 'Figma design files')}"
            names = _joined([f for f in files if f])
            if names:
                text += f", including {names}"
        if figma.get("components"):
            text += f" and {figma['components']} reusable components"
        groups["Design"].append({"text": text + ".", "source": f"Figma — snapshot, synced {synced}"})

    inv = (evidence.get("sources", {}).get("inventory") or {})
    manual_servers = inv.get("servers", []) if isinstance(inv.get("servers"), list) else []
    services = inv.get("services", []) if isinstance(inv.get("services"), list) else []
    if manual_servers or services:
        parts = []
        if manual_servers:
            roles = _joined([s["role"] for s in manual_servers if s.get("role")])
            parts.append(_count(len(manual_servers), "self-managed server", "self-managed servers")
                         + (f" ({roles})" if roles else ""))
        if services:
            parts.append(f"{len(services)} services")
        groups["Infrastructure & operations"].append({
            "text": "Maintained " + " and ".join(parts) + ".",
            "source": "manual inventory (review before relying on this)"})

    for line in inv.get("bullets", []) if isinstance(inv.get("bullets"), list) else []:
        if line:
            groups["Manual notes"].append({"text": line, "source": "manually written in inventory.json"})

    return {name: lines for name, lines in groups.items() if lines}


def render_block(groups: dict[str, list[dict]], synced: str) -> str:
    out = [BEGIN, "### Experience evidence (auto-synced from connected accounts)", "",
           f"Synced {synced} by `/connect` from connected accounts and "
           "`documents/integrations/inventory.json`. These are **draft claims for review**: confirm each against its "
           "source before `/apply` uses it. Never add a token, secret or private repo link here.", ""]
    for name, lines in groups.items():
        out += [f"**{name}**", ""]
        out += [f"- {b['text']} *({b['source']})*" for b in lines]
        out.append("")
    out.append(END)
    return "\n".join(out)


def replace_block(text: str, block: str) -> str:
    """Swap the managed block in place, or insert it at the end of Independent Projects."""
    if BEGIN in text and END in text:
        start, end = text.index(BEGIN), text.index(END) + len(END)
        return text[:start] + block + text[end:]
    marker = "\n## Technical Skills"
    if marker not in text:
        raise SystemExit("01-candidate-profile.md has no '## Technical Skills' heading to insert before")
    i = text.index(marker)
    return text[:i].rstrip("\n") + "\n\n" + block + "\n" + text[i:]


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

INVENTORY_EXAMPLE = {
    "_comment": "Copy/edit this file. No tokens go here. Only facts you can defend in an interview.",
    "servers": [
        {"provider": "Hetzner", "name": "prod-web-1", "role": "reverse proxy + app host",
         "os": "Ubuntu 24.04", "services": ["Nginx", "Docker", "Let's Encrypt", "GitHub Actions runner"]}
    ],
    "services": [
        {"name": "Deployment pipeline", "role": "CI/CD and zero-downtime releases",
         "stack": ["GitHub Actions", "Docker Compose", "Nginx"]}
    ],
    "design": [
        {"name": "Design system", "tool": "Figma", "role": "component library and product flows"}
    ],
    "bullets": [],
}


def cmd_status(root: Path) -> int:
    p = paths(root)
    print("Connector status (credentials stay in each CLI/MCP connector, never in this repo):\n")
    rows = [
        ("GitHub", "gh" if cli_available("gh") else "-", "n/a"),
        ("Vercel", "vercel" if cli_available("vercel") else "-",
         "present" if (p["vercel"].exists() or (p["snapshots"] / "vercel.json").exists()) else "missing"),
        ("Cloud/VPS", "hcloud/doctl/aws" if any(cli_available(c) for c in ("hcloud", "doctl", "aws")) else "-",
         "present" if (p["snapshots"] / "cloud.json").exists() else "missing"),
        ("Cloudflare", "-", "present" if (p["snapshots"] / "cloudflare.json").exists() else "missing"),
        ("Docker", "docker" if cli_available("docker") else "-",
         "present" if (p["snapshots"] / "docker.json").exists() else "missing"),
        ("Figma", "-", "present" if (p["snapshots"] / "figma.json").exists() else "missing"),
        ("Manual inventory", "-", "present" if p["inventory"].exists() else "missing"),
    ]
    print(f"{'Source':<20}{'CLI':<20}{'Snapshot'}")
    for name, cli, snap in rows:
        print(f"{name:<20}{cli:<20}{snap}")
    return 0


def cmd_init(root: Path) -> int:
    p = paths(root)
    p["integrations"].mkdir(parents=True, exist_ok=True)
    p["snapshots"].mkdir(parents=True, exist_ok=True)
    created = []
    if not p["inventory"].exists():
        write_json(p["inventory"], INVENTORY_EXAMPLE)
        created.append(p["inventory"].relative_to(p["root"]).as_posix())
    gitkeep = p["snapshots"] / ".gitkeep"
    if not gitkeep.exists():
        gitkeep.write_text("", encoding="utf-8")
        created.append(gitkeep.relative_to(p["root"]).as_posix())
    print("Created: " + (", ".join(created) if created else "nothing (already initialized)"))
    return 0


def cmd_collect(root: Path, owner: str) -> int:
    p = paths(root)
    evidence = build_evidence(root, owner)
    write_json(p["evidence"], evidence)
    s = evidence["summary"]
    print(f"Wrote {p['evidence'].relative_to(p['root']).as_posix()}: "
          f"{s['github_repos']} repos, {s['vercel_projects']} Vercel projects, "
          f"{s['cloud_servers']} cloud servers, {s['docker_containers']} containers.")
    for name, block in evidence["sources"].items():
        if block["status"] != "ok":
            print(f"  {name}: {block['status']} - {block['detail']}")
    return 0


def cmd_render(root: Path, dry_run: bool, synced: str | None) -> int:
    p = paths(root)
    evidence = read_json(p["evidence"], {})
    if not evidence:
        print("No evidence.json yet - run `collect` first.", file=sys.stderr)
        return 1
    groups = bullets_from_evidence(evidence)
    written = sum(len(lines) for lines in groups.values())
    block = render_block(groups, synced or clean(evidence.get("generated_at"))[:10] or today())
    if dry_run:
        print(block)
        return 0
    if not p["profile"].exists():
        print(f"Profile not found: {p['profile']}", file=sys.stderr)
        return 1
    text = p["profile"].read_text(encoding="utf-8")
    p["profile"].write_text(replace_block(text, block), encoding="utf-8", newline="")
    print(f"Wrote {written} draft bullet(s) to {p['profile'].relative_to(p['root']).as_posix()}.")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(REPO), help="repository root (defaults to this clone)")
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="show which connectors are available")
    sub.add_parser("init", help="scaffold inventory.json and snapshots/")
    collect = sub.add_parser("collect", help="write documents/integrations/evidence.json")
    collect.add_argument("--owner", default="", help="GitHub owner (default: authenticated user)")
    render = sub.add_parser("render", help="write the managed profile block")
    render.add_argument("--dry-run", action="store_true", help="print the block without writing")
    render.add_argument("--synced", default="", help="override the synced date in the block header")
    sync = sub.add_parser("sync", help="collect then render")
    sync.add_argument("--owner", default="")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    if args.command == "status":
        return cmd_status(root)
    if args.command == "init":
        return cmd_init(root)
    if args.command == "collect":
        return cmd_collect(root, args.owner)
    if args.command == "render":
        return cmd_render(root, args.dry_run, args.synced)
    rc = cmd_collect(root, args.owner)
    return rc if rc else cmd_render(root, False, "")


if __name__ == "__main__":
    sys.exit(main())
