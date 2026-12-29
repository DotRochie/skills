"""Tests for practice-project.sh, run through its command line."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
SCRIPT = HERE / "practice-project.sh"
ISSUES = ".scratch/pantry-commands/issues"


def run(*command, cwd=None, env=None):
    env = {**os.environ, **(env or {})}
    return subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True)


class PracticeProjectTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()
        self.project = self.folder / "project"

    def script(self, *args, script=SCRIPT, **options):
        return run(str(script), *map(str, args), **options)

    def create(self, *options):
        result = self.script("create", *options, self.project)
        self.assertEqual(result.returncode, 0, result.stderr)

    def tickets(self):
        return sorted(os.listdir(self.project / ISSUES))

    def spec(self):
        return (self.project / ISSUES).with_name("spec.md").read_text()

    def git(self, *args):
        return run("git", *args, cwd=self.project).stdout.strip()

    def test_create_makes_a_clean_repo_with_no_remote_and_passing_tests(self):
        self.create()
        self.assertEqual(self.git("rev-parse", "--show-toplevel"), str(self.project))
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("rev-list", "--count", "HEAD"), "1")
        self.assertEqual(self.git("remote"), "")
        tests = run("python3", "-m", "unittest", cwd=self.project)
        self.assertEqual(tests.returncode, 0, tests.stderr)

    def test_create_commits_the_skills_as_they_are_in_the_checkout(self):
        checkout = self.folder / "checkout"
        shutil.copytree(REPO / "skills", checkout / "skills")
        shutil.copytree(HERE, checkout / "scripts" / "practice-project")
        script = checkout / "scripts" / "practice-project" / "practice-project.sh"
        source = checkout / "skills" / "engineering" / "implement" / "SKILL.md"
        copy = self.project / ".claude" / "skills" / "implement" / "SKILL.md"

        source.write_text("first edit")
        result = self.script("create", self.project, script=script)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(copy.read_text(), "first edit")
        self.assertIn(".claude/skills/implement/SKILL.md", self.git("ls-files"))
        self.assertTrue((self.project / ".claude/skills/code-review").is_dir())

        source.write_text("second edit")
        result = self.script("reset", self.project, script=script)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(copy.read_text(), "second edit")
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_the_local_markdown_tracker_is_configured(self):
        self.create()
        self.assertIn("docs/agents/issue-tracker.md", (self.project / "CLAUDE.md").read_text())
        tracker = (self.project / "docs/agents/issue-tracker.md").read_text()
        self.assertIn("# Issue tracker: Local Markdown", tracker)

    def test_the_full_spec_has_a_contradicting_ticket_that_blocks_another(self):
        self.create()
        self.assertEqual(
            self.tickets(),
            [
                "01-remove-an-item.md",
                "02-export-to-csv.md",
                "03-show-expiry-dates.md",
                "04-list-expiring-items.md",
            ],
        )
        blocked = (self.project / ISSUES / "04-list-expiring-items.md").read_text()
        self.assertIn("**Blocked by:** 03", blocked)
        self.assertIn("## Expiry dates", self.spec())

    def test_the_buildable_spec_leaves_out_the_contradiction(self):
        self.create("--buildable")
        self.assertEqual(self.tickets(), ["01-remove-an-item.md", "02-export-to-csv.md"])
        self.assertNotIn("expir", self.spec().lower())

    def test_reset_discards_everything_a_run_did(self):
        self.create()
        (self.project / "pantry" / "cli.py").write_text("broken")
        self.git("commit", "-am", "A run's work")
        self.git("switch", "-c", "ticket-1")
        self.git("worktree", "add", ".claude/worktrees/ticket-2")
        (self.project / "stray.txt").write_text("left over")

        result = self.script("reset", self.project)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git("rev-list", "--all", "--count"), "1")
        self.assertEqual(self.git("branch", "--format=%(refname:short)"), "main")
        self.assertEqual(len(self.git("worktree", "list").splitlines()), 1)
        self.assertFalse((self.project / "stray.txt").exists())
        self.assertIn("def main", (self.project / "pantry" / "cli.py").read_text())

    def test_reset_keeps_the_kind_of_spec_the_project_was_created_with(self):
        self.create("--buildable")
        self.script("reset", self.project)
        self.assertEqual(len(self.tickets()), 2)

    def test_reset_refuses_a_directory_the_script_did_not_create(self):
        self.project.mkdir()
        self.git("init")
        (self.project / "precious.txt").write_text("keep me")
        result = self.script("reset", self.project)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("was not created by this script", result.stderr)
        self.assertEqual((self.project / "precious.txt").read_text(), "keep me")

    def test_create_refuses_a_directory_that_already_has_something_in_it(self):
        self.project.mkdir()
        (self.project / "precious.txt").write_text("keep me")
        result = self.script("create", self.project)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(os.listdir(self.project), ["precious.txt"])

    def test_create_refuses_a_directory_inside_another_repo(self):
        run("git", "init", cwd=self.folder)
        result = self.script("create", self.folder / "new" / "project")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("inside another git repo", result.stderr)
        self.assertFalse((self.folder / "new").exists())

    def test_a_relative_directory_is_never_looked_up_in_cdpath(self):
        elsewhere = self.folder / "elsewhere"
        (elsewhere / "project").mkdir(parents=True)
        (elsewhere / "project" / "precious.txt").write_text("keep me")
        for command in ["create", "reset"]:
            with self.subTest(command=command):
                result = self.script(command, "project", cwd=self.folder, env={"CDPATH": str(elsewhere)})
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(os.listdir(elsewhere / "project"), ["precious.txt"])
                self.assertEqual(self.git("rev-list", "--count", "HEAD"), "1")
                self.assertEqual(result.stdout, f"created {self.project} (full spec)\n")

    def test_reset_keeps_the_project_when_it_could_not_be_created_again(self):
        self.create()
        run("git", "init", cwd=self.folder)
        (self.project / "stray.txt").write_text("keep me")
        result = self.script("reset", self.project)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("inside another git repo", result.stderr)
        self.assertEqual((self.project / "stray.txt").read_text(), "keep me")

    def test_an_empty_directory_name_never_means_the_default_project(self):
        default = {"TMPDIR": str(self.folder)}
        self.assertEqual(self.script("create", env=default).returncode, 0)
        stray = self.folder / "practice-project" / "stray.txt"
        stray.write_text("keep me")
        for command in ["create", "reset"]:
            with self.subTest(command=command):
                result = self.script(command, "", env=default)
                self.assertEqual(result.returncode, 2)
                self.assertIn("usage:", result.stderr)
                self.assertTrue(stray.exists())

    def test_reset_refuses_a_copy_of_a_project(self):
        self.create()
        copy = self.folder / "copy"
        run("cp", "-R", str(self.project), str(copy))
        (copy / "precious.txt").write_text("keep me")
        result = self.script("reset", copy)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("was not created by this script", result.stderr)
        self.assertEqual((copy / "precious.txt").read_text(), "keep me")

    def test_reset_refuses_a_marker_it_does_not_understand(self):
        self.create()
        marker = self.project / ".git" / "practice-project"
        for text in ["", "full\n", f"typo\n{self.project}\n"]:
            with self.subTest(text=text):
                marker.write_text(text)
                result = self.script("reset", self.project)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("was not created by this script", result.stderr)
                self.assertEqual(marker.read_text(), text)

    def test_a_global_gitignore_leaves_nothing_out_of_the_commit(self):
        (self.folder / "ignore").write_text(".claude/\n.scratch/\n")
        (self.folder / "gitconfig").write_text(f"[core]\n\texcludesFile = {self.folder / 'ignore'}\n")
        env = {"GIT_CONFIG_GLOBAL": str(self.folder / "gitconfig")}
        result = self.script("create", self.project, env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        committed = self.git("ls-files").splitlines()
        self.assertIn(".claude/skills/implement/SKILL.md", committed)
        self.assertIn(f"{ISSUES}/01-remove-an-item.md", committed)

    def test_it_runs_through_a_symlink(self):
        link = self.folder / "link.sh"
        link.symlink_to(SCRIPT)
        result = self.script("create", self.project, script=link)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git("rev-list", "--count", "HEAD"), "1")

    def test_a_wrong_command_prints_the_usage(self):
        for args in [(), ("destroy",), ("create", "--typo"), ("reset", "a", "b")]:
            with self.subTest(args=args):
                result = self.script(*args)
                self.assertEqual(result.returncode, 2)
                self.assertIn("usage:", result.stderr)


if __name__ == "__main__":
    unittest.main()
