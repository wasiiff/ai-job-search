"""Pure-function checks for tools/sync_projects.py (no network, no gh)."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import sync_projects as sp  # noqa: E402


def repo(name, private=False, home="", stars=0, fork=False, pushed="2026-01-01T00:00:00Z"):
    return {"name": name, "nameWithOwner": f"me/{name}", "description": f"{name} app", "homepageUrl": home,
            "url": f"https://github.com/me/{name}", "primaryLanguage": {"name": "TypeScript"},
            "stargazerCount": stars, "isFork": fork, "isArchived": False, "isPrivate": private, "pushedAt": pushed}


class KeywordTests(unittest.TestCase):
    def test_package_json_maps_deps_and_scopes(self):
        pkg = json.dumps({"dependencies": {"next": "15", "@nestjs/core": "10", "@langchain/langgraph": "0.2",
                                           "wagmi": "2", "left-pad": "1"}})
        self.assertEqual(sp.keywords("package.json", pkg), {"Next.js", "NestJS", "LangGraph", "LangChain", "Wagmi"})

    def test_requirements_and_markers(self):
        self.assertEqual(sp.keywords("requirements.txt", "fastapi==0.1\nlangchain-core\n"), {"FastAPI", "LangChain"})
        self.assertEqual(sp.keywords("foundry.toml", ""), {"Foundry", "Solidity"})
        self.assertEqual(sp.keywords("package.json", "not json"), set())


class EntryTests(unittest.TestCase):
    def test_live_link_precedence(self):
        self.assertEqual(sp.pick_live("https://x.vercel.app", "https://x.com/"), "https://x.com")
        self.assertEqual(sp.pick_live("https://new.vercel.app", "https://old.vercel.app"), "https://new.vercel.app")
        self.assertEqual(sp.pick_live("", "https://github.com/me/x"), "")

    def test_filters_and_private_code_never_linked(self):
        repos = [repo("pub"), repo("secret", private=True), repo("live-private", private=True),
                 repo("forked", fork=True), repo("skipme")]
        vercel = [{"project": "live-private", "url": "https://lp.vercel.app"}, {"project": "lonely", "url": "https://l.vercel.app"}]
        lines, orphans = sp.build_entries(repos, vercel, {"me/pub": ["Next.js"]}, {sp.norm("skipme")})
        text = "\n".join(lines)
        self.assertIn("**pub**", text)
        self.assertIn("Stack: Next.js.", text)
        self.assertNotIn("secret", text)
        self.assertNotIn("forked", text)
        self.assertNotIn("skipme", text)
        self.assertIn("Code: private (do not link).", text)
        self.assertNotIn("github.com/me/live-private", text)
        self.assertTrue(lines[0].startswith("- **live-private**"), "live projects sort first")
        self.assertEqual(orphans, ["- lonely: https://l.vercel.app"])

    def test_block_insert_then_replace_is_idempotent(self):
        doc = "## Independent Projects\n- a\n\n## Technical Skills\n- b\n"
        once = sp.replace_block(doc, sp.render_block(["- x"], [], "2026-01-01"))
        self.assertIn(sp.BEGIN, once)
        self.assertLess(once.index(sp.END), once.index("## Technical Skills"))
        twice = sp.replace_block(once, sp.render_block(["- y"], [], "2026-01-02"))
        self.assertEqual(twice.count(sp.BEGIN), 1)
        self.assertNotIn("- x\n", twice)
        self.assertIn("- y", twice)


if __name__ == "__main__":
    unittest.main()
