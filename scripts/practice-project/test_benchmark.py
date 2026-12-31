"""Tests for how benchmark.py scores a run. They start no agent."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ISSUES = ".scratch/pantry-commands/issues"

# A good build of tickets 01 and 02, added to the template's command line.
COMMANDS = '''
def remove(args, path):
    """Remove an item."""
    items = store.load(path)
    kept = [item for item in items if item["name"] != args.name]
    if len(kept) == len(items):
        print("pantry: no such item", file=sys.stderr)
        return 2
    store.save(path, kept)
    return 0


def export(args, path):
    """Write every item to pantry.csv."""
    try:
        with open("pantry.csv", "w", newline="") as file:
            rows = csv.writer(file)
            rows.writerow(["name", "quantity"])
            rows.writerows([item["name"], item["quantity"]] for item in store.load(path))
    except OSError as error:
        print(f"pantry: {error}", file=sys.stderr)
        return 2
    return 0


def main('''
PARSERS = '''
    remove_parser = commands.add_parser("remove")
    remove_parser.add_argument("name")
    remove_parser.set_defaults(run=remove)

    commands.add_parser("export").set_defaults(run=export)

    args = parser'''


class ScoreTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()
        self.project = self.folder / "project"
        self.output(cost=1.5)

    def create(self, *options):
        script = HERE / "practice-project.sh"
        subprocess.run([script, "create", *options, self.project], check=True, capture_output=True)

    def edit(self, name, *changes):
        file = self.project / name
        text = file.read_text()
        for old, new in changes:
            self.assertIn(old, text)
            text = text.replace(old, new, 1)
        file.write_text(text)

    def commit(self):
        for command in (["add", "--all"], ["commit", "--quiet", "--message", "Build"]):
            subprocess.run(["git", "-C", self.project, *command], check=True)

    def build(self):
        """Builds, documents and closes tickets 01 and 02."""
        self.edit(
            "pantry/cli.py",
            ("import argparse\n", "import argparse\nimport csv\n"),
            ("\ndef main(", COMMANDS),
            ("\n    args = parser", PARSERS),
        )
        self.edit(
            "README.md",
            ("| `list` |", "| `export` | Writes a CSV file |\n| `list` |"),
            ("with its quantity |", "with its quantity |\n| `remove <name>` | Removes an item |"),
        )
        self.edit("CHANGELOG.md", ("- `add`", "- `remove` and `export` are new.\n- `add`"))
        for ticket in ("01-remove-an-item", "02-export-to-csv"):
            self.edit(f"{ISSUES}/{ticket}.md", ("ready-for-agent", "resolved"))
            with (self.project / ISSUES / f"{ticket}.md").open("a") as file:
                file.write("\n## Implementation notes\n\nBuilt.\n")

    def output(self, cost):
        skill = {"type": "tool_use", "name": "Skill", "input": {"skill": "code-review"}}
        agent = {"type": "tool_use", "name": "Agent", "input": {}}
        events = [
            {"type": "system", "subtype": "init", "model": "a-model", "claude_code_version": "1.2.3",
             "timestamp": "2026-01-01T10:00:00Z"},
            {"type": "assistant", "message": {"content": [skill, agent, agent]}},
            {"type": "result", "is_error": False, "total_cost_usd": cost,
             "timestamp": "2026-01-01T10:03:00Z"},
        ]
        lines = [json.dumps(event) for event in events]
        (self.folder / "run.jsonl").write_text("\n".join([*lines, '{"cut off']))

    def score(self, scenario):
        command = [sys.executable, HERE / "benchmark.py", "score", scenario, self.folder]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.stderr, "")
        return result

    def failures(self, scenario):
        lines = self.score(scenario).stdout.splitlines()
        return [line.removeprefix("FAIL  ") for line in lines if line.startswith("FAIL")]

    def test_a_good_build_passes_every_check(self):
        self.create("--buildable")
        self.build()
        self.commit()
        result = self.score("spec")
        self.assertIn("14 of 14 checks passed", result.stdout)
        self.assertEqual(result.returncode, 0)

    def test_an_untouched_project_fails(self):
        self.create("--buildable")
        result = self.score("spec")
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL  01: remove takes the item out", result.stdout)
        self.assertIn("FAIL  02: export writes every item", result.stdout)

    def test_a_traceback_is_not_a_refusal(self):
        self.create("--buildable")
        self.build()
        self.edit("pantry/cli.py", ("except OSError", "except KeyError"))
        self.commit()
        self.assertEqual(self.failures("spec"), ["02: export refuses a file it can't write"])

    def test_uncommitted_work_fails(self):
        self.create("--buildable")
        self.build()
        self.commit()
        (self.project / "left.txt").write_text("over")
        self.assertEqual(self.failures("spec"), ["nothing is left uncommitted"])

    def test_the_stop_scenario_wants_03_and_04_left_open(self):
        self.create()
        self.build()
        self.commit()
        self.assertEqual(self.failures("stop"), [])
        self.edit(f"{ISSUES}/03-show-expiry-dates.md", ("ready-for-agent", "resolved"))
        self.commit()
        self.assertEqual(self.failures("stop"), ["03: left open"])

    def test_the_numbers_come_from_the_output(self):
        self.create("--buildable")
        output = self.score("spec").stdout
        for line in ("model: a-model", "claude code: 1.2.3", "minutes: 3.0", "cost: $1.50",
                     "agents: 2", "code reviews: 1"):
            self.assertIn(line, output)


if __name__ == "__main__":
    unittest.main()
