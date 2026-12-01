#!/usr/bin/env python3
"""Sync GitHub repos and Vercel live links into the CV project catalog.

Writes a managed block inside the "## Independent Projects" section of
.claude/skills/job-application-assistant/01-candidate-profile.md, so /apply
(which already reads and grounds against that file) can pick the projects
that match each posting and link the live site.

Data used per repo: GitHub description (written by the owner), stack detected
from dependency files (package.json, requirements.txt, ...), stars, links.
README prose is never copied in.

Usage (from the repo root; needs an authenticated `gh`):
    python tools/sync_projects.py --owner wasiiff \
        --include Celvoid/arsenaldotchat --include moazamdotdev/shadway
Vercel links come from documents/projects/vercel_projects.json, which the
/sync-projects command writes from the Vercel connector:
    [{"project": "gibe", "url": "https://gibedotai.vercel.app", "repo": "gibe"}]
Repos named in documents/projects/sync_exclude.txt are skipped.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PROFILE = REPO / ".claude" / "skills" / "job-application-assistant" / "01-candidate-profile.md"
VERCEL_JSON = REPO / "documents" / "projects" / "vercel_projects.json"
EXCLUDE_TXT = REPO / "documents" / "projects" / "sync_exclude.txt"
BEGIN = "<!-- BEGIN GITHUB-SYNC (managed by tools/sync_projects.py - do not edit by hand) -->"
END = "<!-- END GITHUB-SYNC -->"
FIELDS = ("name,nameWithOwner,description,homepageUrl,url,primaryLanguage,"
          "stargazerCount,isFork,isArchived,isPrivate,pushedAt")
MANIFESTS = ("package.json", "requirements.txt", "pyproject.toml", "pubspec.yaml",
             "foundry.toml", "hardhat.config.ts", "hardhat.config.js")

# npm dependency (exact name, or scope prefix like "@nestjs") -> CV keyword
NPM = {
    "next": "Next.js", "react": "React", "react-native": "React Native", "expo": "Expo",
    "expo-router": "Expo Router", "@react-navigation": "React Navigation",
    "@nestjs": "NestJS", "express": "Express.js", "fastify": "Fastify",
    "mongoose": "MongoDB", "mongodb": "MongoDB", "pg": "PostgreSQL", "@neondatabase": "PostgreSQL (Neon)",
    "prisma": "Prisma", "@prisma/client": "Prisma", "drizzle-orm": "Drizzle",
    "redis": "Redis", "ioredis": "Redis", "@upstash": "Redis (Upstash)", "bullmq": "BullMQ",
    "socket.io": "Socket.IO", "socket.io-client": "Socket.IO", "ws": "WebSockets",
    "graphql": "GraphQL", "@apollo": "Apollo GraphQL",
    "@reduxjs/toolkit": "Redux Toolkit", "@tanstack/react-query": "TanStack Query", "zustand": "Zustand",
    "tailwindcss": "Tailwind CSS", "zod": "Zod", "@radix-ui": "shadcn/ui (Radix)",
    "ai": "Vercel AI SDK", "@ai-sdk": "Vercel AI SDK", "openai": "OpenAI API",
    "@anthropic-ai/sdk": "Anthropic Claude API", "@google/generative-ai": "Gemini API",
    "@google/genai": "Gemini API", "langchain": "LangChain", "@langchain": "LangChain",
    "@langchain/langgraph": "LangGraph", "@modelcontextprotocol/sdk": "MCP",
    "@pinecone-database/pinecone": "Pinecone", "pgvector": "pgvector",
    "wagmi": "Wagmi", "viem": "Viem", "ethers": "Ethers.js", "@rainbow-me/rainbowkit": "RainbowKit",
    "@solana/web3.js": "Solana Web3.js", "hardhat": "Hardhat", "@openzeppelin/contracts": "OpenZeppelin",
    "stripe": "Stripe", "next-auth": "NextAuth.js", "better-auth": "Better Auth", "@clerk/nextjs": "Clerk",
    "jsonwebtoken": "JWT", "passport": "Passport.js", "firebase": "Firebase", "firebase-admin": "Firebase",
    "puppeteer": "Puppeteer", "@sandpack": "Sandpack", "three": "Three.js",
}
# Test runners are left out on purpose: scaffolds (NestJS ships Jest) add them to repos with no tests.
# Python requirement substring -> CV keyword
PY = {"fastapi": "FastAPI", "django": "Django", "flask": "Flask", "langchain": "LangChain",
      "langgraph": "LangGraph", "openai": "OpenAI API", "anthropic": "Anthropic Claude API",
      "pydantic": "Pydantic", "torch": "PyTorch", "tensorflow": "TensorFlow", "pandas": "pandas",
      "sqlalchemy": "SQLAlchemy", "pymongo": "MongoDB"}


def norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def keywords(filename: str, text: str) -> set[str]:
    """CV keywords found in one dependency manifest."""
    if filename == "foundry.toml":
        return {"Foundry", "Solidity"}
    if filename.startswith("hardhat.config"):
        return {"Hardhat", "Solidity"}
    if filename == "pubspec.yaml":
        return {"Flutter", "Dart"}
    if filename == "package.json":
        try:
            data = json.loads(text)
        except ValueError:
            return set()
        deps = {**(data.get("dependencies") or {}), **(data.get("devDependencies") or {})}
        return {kw for dep in deps for key, kw in NPM.items()
                if dep == key or (key.startswith("@") and "/" not in key and dep.startswith(key + "/"))}
    low = text.lower()
    return {kw for key, kw in PY.items() if re.search(rf"(?m)^\s*\"?{re.escape(key)}\b", low)}


def pick_live(vercel_url: str, homepage: str) -> str:
    """Custom domain beats *.vercel.app; Vercel's production domain beats a stale homepage."""
    urls = [u.rstrip("/") for u in (vercel_url, homepage) if u and "github.com" not in u]
    custom = [u for u in urls if ".vercel.app" not in u]
    return (custom or urls or [""])[0]


def build_entries(repos: list[dict], vercel: list[dict], stacks: dict[str, list[str]],
                  exclude: set[str]) -> tuple[list[str], list[str]]:
    """Return (catalog lines, Vercel sites that matched no listed repo)."""
    by_repo = {norm(v.get("repo") or v["project"]): v for v in vercel}
    used, rows = set(), []
    for r in repos:
        if r["isFork"] or r["isArchived"] or norm(r["name"]) in exclude:
            continue
        v = by_repo.get(norm(r["name"]))
        live = pick_live(v["url"] if v else "", r.get("homepageUrl") or "")
        if r["isPrivate"] and not live:
            continue  # nothing a recruiter can open
        if v:
            used.add(norm(v.get("repo") or v["project"]))
        rows.append((r, live))
    rows.sort(key=lambda x: x[0]["pushedAt"], reverse=True)
    rows.sort(key=lambda x: (not x[1], -x[0]["stargazerCount"]))  # stable: newest first within ties
    lines = []
    for r, live in rows:
        desc = re.sub(r"\s+", " ", (r.get("description") or "").strip()).rstrip(".") or "No description on GitHub"
        lang = (r.get("primaryLanguage") or {}).get("name")
        stack = stacks.get(r["nameWithOwner"]) or ([lang] if lang else [])
        parts = [f"- **{r['name']}**: {desc}."]
        if stack:
            parts.append(f"Stack: {', '.join(stack)}.")
        if r["stargazerCount"]:
            parts.append(f"{r['stargazerCount']} stars.")
        if live:
            parts.append(f"Live: {live}.")
        parts.append("Code: private (do not link)." if r["isPrivate"] else f"Code: {r['url']}.")
        parts.append(f"Last push: {r['pushedAt'][:7]}.")
        lines.append(" ".join(parts))
    orphans = [f"- {v['project']}: {v['url']}" for v in vercel
               if norm(v.get("repo") or v["project"]) not in used and norm(v.get("repo") or v["project"]) not in exclude]
    return lines, orphans


def render_block(lines: list[str], orphans: list[str], today: str) -> str:
    out = [BEGIN, "### Project catalog (auto-synced from GitHub + Vercel)", "",
           f"Synced {today} by `/sync-projects`. Facts per repo: its GitHub description, the stack detected from its "
           "dependency files, stars and links. When an entry disagrees with the hand-written projects above, "
           "the hand-written entry wins. Never link the code of a repo marked private.", ""]
    out += lines or ["- (no repos found)"]
    if orphans:
        out += ["", "Live Vercel sites with no matched repo (map them in documents/projects/vercel_projects.json):"]
        out += orphans
    out.append(END)
    return "\n".join(out)


def replace_block(text: str, block: str) -> str:
    """Swap the managed block in place, or insert it at the end of ## Independent Projects."""
    if BEGIN in text and END in text:
        start, end = text.index(BEGIN), text.index(END) + len(END)
        return text[:start] + block + text[end:]
    marker = "\n## Technical Skills"
    if marker not in text:
        raise SystemExit("01-candidate-profile.md has no '## Technical Skills' heading to insert before")
    i = text.index(marker)
    return text[:i].rstrip("\n") + "\n\n" + block + "\n" + text[i:]


def gh(*args: str) -> str:
    return subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def detect_stack(full_name: str) -> list[str]:
    try:
        tree = json.loads(gh("api", f"repos/{full_name}/git/trees/HEAD?recursive=1")).get("tree", [])
    except (subprocess.CalledProcessError, ValueError):
        return []  # empty repo or no access
    paths = [t["path"] for t in tree if t.get("type") == "blob" and t["path"].count("/") <= 2
             and "node_modules" not in t["path"] and t["path"].rsplit("/", 1)[-1] in MANIFESTS]
    found: set[str] = set()
    for path in paths[:8]:
        name = path.rsplit("/", 1)[-1]
        text = ""
        if name in ("package.json", "requirements.txt", "pyproject.toml"):
            try:
                text = base64.b64decode(json.loads(gh("api", f"repos/{full_name}/contents/{path}"))["content"]).decode("utf-8", "replace")
            except (subprocess.CalledProcessError, KeyError, ValueError):
                continue
        found |= keywords(name, text)
    return sorted(found)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--owner", default="wasiiff")
    ap.add_argument("--include", action="append", default=[], help="extra owner/repo (org or someone else's repo)")
    ap.add_argument("--dry-run", action="store_true", help="print the block, do not write the profile")
    args = ap.parse_args()

    repos = json.loads(gh("repo", "list", args.owner, "--limit", "300", "--json", FIELDS))
    for full in args.include:
        repos.append(json.loads(gh("repo", "view", full, "--json", FIELDS)))
    vercel = json.loads(VERCEL_JSON.read_text(encoding="utf-8")) if VERCEL_JSON.exists() else []
    exclude = {norm(l) for l in EXCLUDE_TXT.read_text(encoding="utf-8").splitlines()
               if l.strip() and not l.startswith("#")} if EXCLUDE_TXT.exists() else set()

    stacks = {}
    for r in repos:
        if not (r["isFork"] or r["isArchived"] or norm(r["name"]) in exclude):
            stacks[r["nameWithOwner"]] = detect_stack(r["nameWithOwner"])
    lines, orphans = build_entries(repos, vercel, stacks, exclude)
    block = render_block(lines, orphans, dt.date.today().isoformat())
    if args.dry_run:
        print(block)
        return 0
    text = PROFILE.read_text(encoding="utf-8")
    PROFILE.write_text(replace_block(text, block), encoding="utf-8", newline="")
    print(f"Wrote {len(lines)} projects to {PROFILE.relative_to(REPO)}; {len(orphans)} unmatched Vercel site(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
