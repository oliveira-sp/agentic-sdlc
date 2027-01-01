#!/usr/bin/env python3
"""Validate config payload frontmatter and the reviewer's read-only permissions."""

from pathlib import Path
import re
import unittest


CONFIG = Path(__file__).resolve().parent.parent / "config"


def read_frontmatter(path):
    text = path.read_text()
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if match is None:
        raise AssertionError(f"{path} has no YAML frontmatter")
    return match.group(1)


def parse_scalars(frontmatter):
    scalars = {}
    for line in frontmatter.splitlines():
        if not line or line[0].isspace() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if sep:
            scalars[key.strip()] = value.strip()
    return scalars


def parse_permissions(frontmatter):
    entries = []
    current = None
    in_permissions = False
    for line in frontmatter.splitlines():
        if not line or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace():
            in_permissions = line.partition(":")[0].strip() == "permissions"
            current = None
            continue
        if not in_permissions:
            continue
        stripped = line.strip()
        if stripped.startswith("- "):
            current = {}
            entries.append(current)
            stripped = stripped[2:]
        if current is not None:
            key, sep, value = stripped.partition(":")
            if sep:
                current[key.strip()] = value.strip().strip('"')
    return entries


class PayloadTests(unittest.TestCase):
    def test_every_skill_declares_matching_name_and_description(self):
        skills = sorted(
            path for path in (CONFIG / "skills").iterdir() if path.is_dir()
        )
        self.assertTrue(skills)
        for skill in skills:
            skill_md = skill / "SKILL.md"
            self.assertTrue(skill_md.is_file(), f"{skill.name} is missing SKILL.md")
            meta = parse_scalars(read_frontmatter(skill_md))
            self.assertEqual(meta.get("name"), skill.name)
            self.assertTrue(
                meta.get("description"), f"{skill.name} has no description"
            )

    def test_every_agent_declares_description_and_mode(self):
        agents = sorted((CONFIG / "agents").glob("*.md"))
        self.assertTrue(agents)
        for agent in agents:
            meta = parse_scalars(read_frontmatter(agent))
            self.assertTrue(meta.get("description"), f"{agent.name} has no description")
            self.assertTrue(meta.get("mode"), f"{agent.name} has no mode")


class ReviewSkillTests(unittest.TestCase):
    def setUp(self):
        self.path = CONFIG / "skills" / "review" / "SKILL.md"
        self.assertTrue(self.path.is_file(), "config/skills/review/SKILL.md is missing")
        self.text = self.path.read_text()
        self.meta = parse_scalars(read_frontmatter(self.path))

    def test_declares_review_skill_with_discovery_description(self):
        self.assertEqual(self.meta.get("name"), "review")
        self.assertTrue(self.meta.get("description"))
        self.assertIn("@review", self.text)

    def test_delegates_to_the_reviewer_subagent(self):
        self.assertIn("`reviewer`", self.text)
        self.assertIn("subagent", self.text)

    def test_requires_understanding_the_code_before_judging(self):
        for marker in (
            "Understand first",
            "data flow",
            "callers",
            "grep",
            "expected load",
            "unverified",
        ):
            self.assertIn(marker, self.text)

    def test_requires_concrete_case_reread_and_smallest_fix(self):
        for marker in (
            "concrete case",
            "Re-read",
            "smallest fix",
            "  Fix:",
        ):
            self.assertIn(marker, self.text)

    def test_provides_what_to_look_for_checklist_and_anti_noise_rules(self):
        for marker in (
            "What to look for",
            "Bugs",
            "last item",
            "rounding",
            "time zones",
            "shared function",
            "Safety and data loss",
            "Scale and concurrency",
            "check-then-write",
            "Missing tests",
            "Meaningful speed",
            "Lean code",
            "YAGNI",
            "near-copies",
            "style taste",
            "consider",
        ):
            self.assertIn(marker, self.text)

    def test_conditions_unmet_requirement_findings_on_supplied_spec(self):
        self.assertIn("Requirement/spec", self.text)
        self.assertIn("Requirement/spec: not supplied", self.text)
        self.assertIn(
            "only when a requirement/spec was supplied", self.text
        )
        self.assertIn("do not infer requirements", self.text)

    def test_handles_acknowledged_shortcuts_and_remaining_risk_cases(self):
        for marker in (
            "`shortcut:` (or older `ponytail:`)",
            "decision, not a finding",
            "unless the expected load already crosses it",
            "O(n²)",
            "transaction",
        ):
            self.assertIn(marker, self.text)

    def test_report_is_numbered_ordered_plain_english_with_a_verdict(self):
        for marker in (
            "plain English",
            "Number findings continuously",
            "blocking]` first, then `[non-blocking]`, then `[question]`",
            "Verdict: <Ship. | Fix <numbers> first.>",
            "what happens if the finding is left unfixed",
            "Conclusion: <summary; include what was checked>",
            "Lean: -<N> lines possible.",
        ):
            self.assertIn(marker, self.text)

    def test_report_format_has_summary_optional_not_checked_and_finding_fields(self):
        for marker in (
            "What this change does:",
            "Conclusion:",
            "Not checked:",
            "Findings:",
            "[blocking|non-blocking|question]",
            "Impact:",
            "Evidence:",
            "Fix:",
            "Verified:",
            "Unverified:",
        ):
            self.assertIn(marker, self.text)
        for unwanted in ("Must fix", "Should fix", "Nice to have"):
            self.assertNotIn(unwanted, self.text)


class ReviewerAgentTests(unittest.TestCase):
    def setUp(self):
        self.path = CONFIG / "agents" / "reviewer.md"
        self.assertTrue(self.path.is_file(), "config/agents/reviewer.md is missing")
        self.frontmatter = read_frontmatter(self.path)
        self.meta = parse_scalars(self.frontmatter)
        self.permissions = parse_permissions(self.frontmatter)

    def test_is_a_described_subagent(self):
        self.assertEqual(self.meta.get("mode"), "subagent")
        self.assertTrue(self.meta.get("description"))

    def test_denies_everything_by_default(self):
        self.assertTrue(self.permissions)
        self.assertEqual(
            self.permissions[0],
            {"action": "*", "resource": "*", "effect": "deny"},
        )

    def test_allows_only_read_only_inspection_and_review_skill(self):
        allowed = {
            (entry.get("action"), entry.get("resource"))
            for entry in self.permissions
            if entry.get("effect") == "allow"
        }
        self.assertEqual(
            allowed,
            {
                ("read", "*"),
                ("glob", "*"),
                ("grep", "*"),
                ("skill", "review"),
            },
        )

    def test_defers_report_format_to_the_review_skill(self):
        body = self.path.read_text().split("---", 2)[2]
        self.assertIn("`review` skill", body)
        self.assertIn("required format", body)
        self.assertNotIn("`Conclusion` line, then", body)

    def test_judges_requirements_only_from_the_supplied_spec(self):
        body = self.path.read_text().split("---", 2)[2]
        self.assertIn("supplied requirement/spec", body)
        self.assertIn("infer requirements", body)

    def test_grants_no_entries_outside_the_deny_by_default_allowlist(self):
        effects = {entry.get("effect") for entry in self.permissions}
        self.assertEqual(effects, {"deny", "allow"})
        denies = [
            (entry.get("action"), entry.get("resource"))
            for entry in self.permissions
            if entry.get("effect") == "deny"
        ]
        self.assertEqual(denies, [("*", "*")])


if __name__ == "__main__":
    unittest.main()
