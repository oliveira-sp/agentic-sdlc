#!/usr/bin/env python3
"""Validate config payload frontmatter and review skill/agent contracts."""

from pathlib import Path
import fnmatch
import re
import unittest


CONFIG = Path(__file__).resolve().parent.parent / "config"


def read_frontmatter(path):
    text = path.read_text()
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if match is None:
        raise AssertionError(f"{path} has no YAML frontmatter")
    return match.group(1)


def read_body(path):
    return path.read_text().split("---", 2)[2]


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

    def test_describes_the_supported_targets_and_path_filter(self):
        for marker in (
            "Uncommitted changes",
            "Current branch vs base",
            "Explicit commit range",
            "Specific paths",
            "No argument",
            "-- <paths>",
        ):
            self.assertIn(marker, self.text)

    def test_keeps_the_requirement_context_local(self):
        self.assertIn("Requirement/spec", self.text)
        self.assertIn("Requirement/spec: not supplied", self.text)
        self.assertIn("never fetch one", self.text)

    def test_resolves_a_full_remote_tracking_base(self):
        for marker in (
            "full remote-tracking ref",
            "keep `origin/`",
            "`origin/main`",
            "`origin/master`",
            "local `main`",
            "`master`",
        ):
            self.assertIn(marker, self.text)
        self.assertNotIn("strip the `origin/` prefix", self.text)

    def test_requires_a_base_only_for_branch_vs_base_targets(self):
        self.assertIn("only for branch-vs-base targets", self.text)
        self.assertIn("needs a base", self.text)
        self.assertNotIn("If no base resolves and the user gave no range", self.text)

    def test_single_commit_review_uses_root_safe_commands(self):
        self.assertIn("git diff-tree --root --no-commit-id -p <rev>", self.text)
        self.assertIn(
            "git diff-tree --root --no-commit-id --name-status -r <rev>", self.text
        )
        self.assertNotIn("<rev>^", self.text)

    def test_resolves_locally_without_network(self):
        self.assertIn("never fetch", self.text)
        self.assertIn("network", self.text)
        self.assertIn("local git only", self.text)

    def test_assembles_a_self_contained_brief(self):
        for marker in (
            "Target and scope",
            "Tree state",
            "Change set",
            "Requirement/spec",
            "Repo conventions",
            "Scope limits",
            "documented test/lint commands",
            "exact git commands used",
        ):
            self.assertIn(marker, self.text)

    def test_brief_includes_test_commands_and_does_not_forbid_running_tests(self):
        self.assertIn("run shell commands", self.text)
        self.assertIn("cannot edit, use GitLab, or spawn subagents", self.text)
        self.assertIn("documented test/lint commands", self.text)
        self.assertIn("concrete test/lint commands", self.text)
        self.assertNotIn("Do not run tests", self.text)
        self.assertNotIn("reviewer has no shell", self.text)

    def test_does_not_duplicate_reviewer_criteria_or_report_format(self):
        for duplicated in (
            "Understand first",
            "Classify findings",
            "What to look for",
            "Anti-noise",
            "Required report format",
            "Findings: none",
            "[blocking|non-blocking|question]",
            "Verdict: <Ship.",
        ):
            self.assertNotIn(duplicated, self.text)

    def test_verifies_findings_before_reporting(self):
        self.assertIn("Verify and report", self.text)
        self.assertIn("Drop findings", self.text)
        self.assertIn("working tree must stay unchanged", self.text)
        self.assertIn("findings are reported only", self.text)

    def test_stops_cleanly_when_nothing_to_review(self):
        self.assertIn("Nothing to review: <what was checked>", self.text)
        self.assertIn("stop without launching the reviewer", self.text)


class ReviewerAgentTests(unittest.TestCase):
    def setUp(self):
        self.path = CONFIG / "agents" / "reviewer.md"
        self.assertTrue(self.path.is_file(), "config/agents/reviewer.md is missing")
        self.frontmatter = read_frontmatter(self.path)
        self.meta = parse_scalars(self.frontmatter)
        self.permissions = parse_permissions(self.frontmatter)
        self.body = read_body(self.path)

    def test_is_a_described_subagent(self):
        self.assertEqual(self.meta.get("mode"), "subagent")
        self.assertTrue(self.meta.get("description"))

    def test_denies_everything_by_default(self):
        self.assertTrue(self.permissions)
        self.assertEqual(
            self.permissions[0],
            {"action": "*", "resource": "*", "effect": "deny"},
        )

    def test_allows_file_inspection_and_shell(self):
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
                ("shell", "*"),
            },
        )
        self.assertNotIn("skill", {entry.get("action") for entry in self.permissions})

    def test_denies_mutating_remote_destructive_and_sensitive_shell_commands(self):
        deny_patterns = [
            entry.get("resource")
            for entry in self.permissions
            if entry.get("action") == "shell" and entry.get("effect") == "deny"
        ]
        self.assertTrue(deny_patterns)
        for command in (
            "git push origin HEAD",
            "git commit -m test",
            "git reset --hard",
            "git checkout -- .",
            "git clean -fd",
            "git add -- file",
            "git rebase main",
            "git merge main",
            "git stash",
            "rm -rf build",
            "glab mr create",
            "gh pr create",
            "curl https://example.com",
            "wget https://example.com",
            "ssh host",
            "scp file host:",
            "rsync -a a b",
            "sudo ls",
            "make install",
        ):
            self.assertTrue(
                any(fnmatch.fnmatchcase(command, pattern) for pattern in deny_patterns),
                f"{command} is not denied",
            )
        for command in (
            "python3 scripts/test-config-payload.py -v",
            "make test",
            "pytest -q",
            "git status --short",
            "git diff",
            "git log -1 --oneline",
        ):
            self.assertFalse(
                any(fnmatch.fnmatchcase(command, pattern) for pattern in deny_patterns),
                f"{command} is unexpectedly denied",
            )

    def test_is_self_contained_and_owns_review_criteria(self):
        for marker in (
            "Understand first",
            "Classify findings",
            "What to look for",
            "Anti-noise",
            "concrete case",
            "Re-read",
            "smallest fix",
            "data flow",
            "callers",
            "grep",
            "expected load",
            "unverified",
        ):
            self.assertIn(marker, self.body)
        self.assertNotIn("`review` skill", self.body)
        self.assertNotIn("Load the `review` skill", self.body)

    def test_owns_the_checklist_and_triage_rules(self):
        for marker in (
            "Bugs",
            "last item",
            "rounding",
            "time zones",
            "shared function",
            "Safety and data loss",
            "Scale and concurrency",
            "check-then-write",
            "O(n²)",
            "transaction",
            "Missing tests",
            "Meaningful speed",
            "Lean code",
            "YAGNI",
            "near-copies",
            "style taste",
            "consider",
            "`shortcut:` (or older `ponytail:`)",
            "decision, not a finding",
            "unless the expected load already crosses it",
        ):
            self.assertIn(marker, self.body)

    def test_judges_requirements_only_from_the_supplied_spec(self):
        for marker in (
            "Requirement/spec: not supplied",
            "only when a requirement/spec was supplied",
            "do not infer requirements",
        ):
            self.assertIn(marker, self.body)

    def test_runs_documented_tests_and_reports_the_results(self):
        full_text = self.path.read_text()
        for marker in (
            "documented tests and linters",
            "Report what you ran",
            "mark tests you did not run as `Unverified`",
        ):
            self.assertIn(marker, self.body)
        self.assertNotIn("no shell", full_text)
        self.assertNotIn("cannot edit files, run commands", self.body)

    def test_owns_the_report_rules_and_format(self):
        for marker in (
            "plain English",
            "Number findings continuously",
            "blocking]` first, then `[non-blocking]`, then `[question]`",
            "Verdict: <Ship. | Fix <numbers> first.>",
            "what happens if the finding is left unfixed",
            "Lean: -<N> lines possible.",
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
            "Findings: none",
        ):
            self.assertIn(marker, self.body)
        for unwanted in ("Must fix", "Should fix", "Nice to have"):
            self.assertNotIn(unwanted, self.body)

    def test_grants_no_entries_outside_the_deny_by_default_allowlist(self):
        effects = {entry.get("effect") for entry in self.permissions}
        self.assertEqual(effects, {"deny", "allow"})
        denies = [
            (entry.get("action"), entry.get("resource"))
            for entry in self.permissions
            if entry.get("effect") == "deny"
        ]
        self.assertEqual(denies[0], ("*", "*"))
        self.assertTrue(all(action == "shell" for action, _ in denies[1:]))


if __name__ == "__main__":
    unittest.main()
