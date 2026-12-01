"""Guards for the tracked, generic interview playbooks."""
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PLAYBOOKS = REPO / "templates" / "interview" / "playbooks"
SCAFFOLDS = REPO / "templates" / "interview" / "scaffolds"
NAME = "common ai-engineer fullstack frontend backend mobile web3 platform-devops".split()
REQUIRED_SECTIONS = ("Use when", "What this round usually probes", "Core question bank",
                     "Design / system-design drills", "Coding / DSA drills",
                     "STAR mapping", "Honesty rules", "Drills to queue")


class PlaybookTests(unittest.TestCase):
    def test_every_named_playbook_exists_with_the_expected_structure(self):
        for name in NAME:
            with self.subTest(playbook=name):
                path = PLAYBOOKS / f"{name}.md"
                self.assertTrue(path.is_file(), f"missing playbook {name}.md")
                text = path.read_text(encoding="utf-8")
                self.assertTrue(text.startswith(f"# "), "playbook must start with a title")
                for section in REQUIRED_SECTIONS:
                    self.assertIn(section, text, f"{name}.md lost section {section!r}")
                self.assertGreaterEqual(text.count("- "), 15,
                                        f"{name}.md has too few concrete prompts")

    def test_playbooks_are_generic_no_personal_or_company_data(self):
        for name in NAME:
            text = (PLAYBOOKS / f"{name}.md").read_text(encoding="utf-8")
            for forbidden in ("Acme Corp", "[YOUR_", "PLACEHOLDER", "Example Employer"):
                self.assertNotIn(forbidden, text, f"{name}.md must stay generic: {forbidden}")

    def test_readme_table_lists_every_playbook(self):
        readme = (PLAYBOOKS / "README.md").read_text(encoding="utf-8")
        for name in NAME:
            self.assertIn(f"`{name}.md`", readme)
        self.assertIn("Drills to queue", readme)

    def test_scaffolds_are_present_and_generic(self):
        for name in ("lessons.md", "dsa-plan.md", "mocks-README.md"):
            path = SCAFFOLDS / name
            self.assertTrue(path.is_file(), f"missing scaffold {name}")
            self.assertNotIn("Acme Corp", path.read_text(encoding="utf-8"))

    def test_interview_kb_folder_is_ignored_but_readme_is_tracked(self):
        ignore = (REPO / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("documents/interview/**", ignore)
        self.assertTrue((PLAYBOOKS / "README.md").is_file())
