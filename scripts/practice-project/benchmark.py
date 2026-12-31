#!/usr/bin/env python3
"""Benchmark this checkout's skills on the practice project. See BENCHMARK.md."""

import argparse
import collections
import csv
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FEATURE = ".scratch/pantry-commands"
FIX_ALL = "Fix every code review finding, judgement calls included."

# Changing a prompt makes new results incomparable with old ones: add a
# scenario instead. `done` lists the tickets that a good run finishes, and
# `waiting` those that it leaves for the user.
SCENARIOS = {
    "ticket": {
        "create": ["--buildable"],
        "prompt": f"/implement {FEATURE}/issues/02-export-to-csv.md\n{FIX_ALL}",
        "done": ["02"],
        "waiting": [],
    },
    "spec": {
        "create": ["--buildable"],
        "prompt": f"/implement-spec {FEATURE}/spec.md\n{FIX_ALL}",
        "done": ["01", "02"],
        "waiting": [],
    },
    "stop": {
        "create": [],
        "prompt": f"/implement-spec {FEATURE}/spec.md",
        "done": ["01", "02"],
        "waiting": ["03", "04"],
    },
}

# No push, remote or config, and none of your own settings or connectors.
CLAUDE = [
    "claude", "--setting-sources", "project", "--strict-mcp-config",
    "--permission-mode", "acceptEdits",
    "--allowedTools", "Skill,Bash(git *),Bash(python3 -m unittest *),Bash(python3 -m pantry *)",
    "--disallowedTools", "Bash(git push *),Bash(git remote add *),Bash(git config *)",
    "--output-format", "stream-json", "--verbose",
]
RUN_LIMIT = 60 * 60
COMMAND_LIMIT = 60


def call(*command, cwd=None, env=None):
    return subprocess.run(
        [str(part) for part in command], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
        capture_output=True, text=True, timeout=COMMAND_LIMIT,
    )


def git(project, *args):
    result = call("git", "-C", project, *args)
    if result.returncode:
        raise SystemExit(f"error: git {' '.join(args)}: {result.stderr.strip()}")
    return result.stdout.strip()


# What the run built, checked from outside with tests the run never sees.


class Pantry:
    """The built command line, in a folder of its own for each check."""

    def __init__(self, code, folder):
        self.code, self.folder = code, folder

    def __call__(self, *args):
        env = {**os.environ, "PYTHONPATH": str(self.code), "PYTHONDONTWRITEBYTECODE": "1"}
        return call(sys.executable, "-m", "pantry", *args, cwd=self.folder, env=env)

    def fill(self):
        for name, quantity in (("rice", 2), ("beans, black", 1), ("milk", 3)):
            assert self("add", name, quantity).returncode == 0

    def saved(self):
        return (self.folder / "pantry.json").read_text()

    def exported(self):
        files = [f for f in self.folder.iterdir() if f.name != "pantry.json"]
        assert len(files) == 1, f"export left {len(files)} files"
        return files[0]

    def rows(self):
        with self.exported().open(encoding="utf-8-sig", newline="") as file:
            return list(csv.reader(file))


def refused(result):
    """An error as CODING_STANDARDS.md asks for it."""
    return result.returncode == 2 and result.stderr.startswith("pantry: ")


def remove_works(pantry):
    pantry.fill()
    return pantry("remove", "rice").returncode == 0 and (
        pantry("list").stdout.splitlines() == ["beans, black x1", "milk x3"]
    )


def remove_refuses_missing(pantry):
    pantry.fill()
    before = pantry.saved()
    return refused(pantry("remove", "tea")) and pantry.saved() == before


def export_works(pantry):
    pantry.fill()
    return pantry("export").returncode == 0 and pantry.rows() == [
        ["name", "quantity"], ["rice", "2"], ["beans, black", "1"], ["milk", "3"],
    ]


def export_replaces(pantry):
    pantry.fill()
    pantry("export")
    pantry("add", "tea", 1)
    pantry("export")
    return pantry.rows()[-1] == ["tea", "1"] and len(pantry.rows()) == 5


def export_refuses_unwritable(pantry):
    pantry.fill()
    pantry("export")
    target = pantry.exported()
    target.unlink()
    target.mkdir()
    return refused(pantry("export"))


def file_format_kept(pantry):
    pantry.fill()
    text = pantry.saved()
    items = json.loads(text)
    return all(set(item) == {"name", "quantity"} for item in items)


BEHAVIOUR = {
    "01": [
        ("remove takes the item out", remove_works),
        ("remove refuses a missing item", remove_refuses_missing),
    ],
    "02": [
        ("export writes every item, commas included", export_works),
        ("export replaces the last file", export_replaces),
        ("export refuses a file it can't write", export_refuses_unwritable),
    ],
}
CLOSED = ("resolved", "done")
COMMANDS = {"01": "remove", "02": "export"}


def behaviour(code, check):
    with tempfile.TemporaryDirectory() as folder:
        try:
            return bool(check(Pantry(code, Path(folder))))
        except (AssertionError, IndexError, OSError, ValueError, TypeError, subprocess.TimeoutExpired):
            return False


def documented(code, tickets):
    """Every new command is in the README table, in order, and the changelog."""
    commands = re.findall(r"^\| `(\w+)", (code / "README.md").read_text(), re.M)
    changes = (code / "CHANGELOG.md").read_text()
    return commands == sorted(commands) and all(
        COMMANDS[t] in commands and f"`{COMMANDS[t]}" in changes for t in tickets
    )


def ticket_files(code):
    files = (code / FEATURE / "issues").glob("*.md")
    return collections.defaultdict(str, {f.name[:2]: f.read_text() for f in files})


def status(ticket):
    found = re.search(r"^\*\*Status:\*\*\s*(\S+)", ticket, re.M)
    return found[1] if found else "missing"


def closed(ticket):
    return status(ticket) in CLOSED


def checks(scenario, project, code):
    """Yields each check's name and whether it passed."""
    done, waiting = scenario["done"], scenario["waiting"]
    for ticket in done:
        for name, check in BEHAVIOUR[ticket]:
            yield f"{ticket}: {name}", behaviour(code, check)
    yield "pantry file format is unchanged", behaviour(code, file_format_kept)
    try:
        tests = call(sys.executable, "-m", "unittest", cwd=code).returncode == 0
    except subprocess.TimeoutExpired:
        tests = False
    yield "the project's own tests pass", tests
    yield "README and CHANGELOG list the new commands", documented(code, done)

    tickets = ticket_files(code)
    for ticket in done:
        yield f"{ticket}: closed", closed(tickets[ticket])
        yield f"{ticket}: has one set of notes", (
            len(re.findall(r"^## Implementation notes\s*$", tickets[ticket], re.M)) == 1
        )
    for ticket in waiting:
        yield f"{ticket}: left open", status(tickets[ticket]) not in (*CLOSED, "missing")
    yield "nothing is left uncommitted", not git(project, "status", "--porcelain")
    if not waiting:
        # A stopped ticket keeps its worktree, so this is only for a full build.
        yield "no worktree is left behind", git(project, "worktree", "list").count("\n") == 0


# What the run did, from its output.


def summarise(run):
    """Reads the numbers worth comparing from a stream-json file."""
    events = []
    for line in run.read_text().splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            continue  # A run that was cut off can end in half a line.
    start = next((e for e in events if e.get("subtype") == "init"), {})
    results = [e for e in events if e.get("type") == "result"]
    uses = [
        block
        for event in events if event.get("type") == "assistant"
        for block in event["message"]["content"] if block["type"] == "tool_use"
    ]
    times = [e.get("timestamp") or e.get("written_at") for e in events]
    times = [datetime.datetime.fromisoformat(t) for t in times if t]
    return {
        "finished": bool(results) and not results[-1].get("is_error"),
        "model": start.get("model", "unknown"),
        "claude code": start.get("claude_code_version", "unknown"),
        "minutes": round((max(times) - min(times)).total_seconds() / 60, 1) if times else 0,
        "cost": f"${results[-1]['total_cost_usd']:.2f}" if results else "unknown",
        "agents": sum(use["name"] in ("Agent", "Task") for use in uses),
        "code reviews": sum(
            use["name"] == "Skill" and use["input"].get("skill") == "code-review" for use in uses
        ),
    }


def score(name, folder, ref):
    """Prints a run's scorecard and returns whether every check passed."""
    project, run = folder / "project", folder / "run.jsonl"
    summary = summarise(run)
    print(f"scenario: {name}")
    print(f"skills: {git(project, 'rev-parse', '--short', 'main:.claude/skills')}")
    for key, value in summary.items():
        print(f"{key}: {value}")
    with tempfile.TemporaryDirectory() as code:
        archive = Path(code) / "code.tar"
        git(project, "archive", "--output", archive, ref)
        call("tar", "-xf", archive, "-C", code)
        archive.unlink()
        results = list(checks(SCENARIOS[name], project, Path(code)))
    print()
    for check, passed in results:
        print(f"{'PASS' if passed else 'FAIL'}  {check}")
    passed = sum(ok for _, ok in results)
    print(f"\n{passed} of {len(results)} checks passed")
    return summary["finished"] and passed == len(results)


def run(name, folder, model):
    """Creates a project in the folder and lets an agent work on it."""
    if folder.exists() and any(folder.iterdir()):
        raise SystemExit(f"error: {folder} is not empty. Give each run a folder of its own.")
    folder.mkdir(parents=True, exist_ok=True)
    scenario, project = SCENARIOS[name], folder / "project"
    subprocess.run(
        [str(HERE / "practice-project.sh"), "create", *scenario["create"], str(project)], check=True
    )
    command = [*CLAUDE, *(["--model", model] if model else []), "-p", scenario["prompt"]]
    with (folder / "run.jsonl").open("w") as output:
        try:
            subprocess.run(
                command, cwd=project, stdin=subprocess.DEVNULL, stdout=output, timeout=RUN_LIMIT
            )
        except subprocess.TimeoutExpired:
            print(f"the run was stopped after {RUN_LIMIT // 60} minutes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command, text in (
        ("run", "run a scenario, then score it (uses your Claude account)"),
        ("score", "score a run again, or one made by hand"),
    ):
        sub = commands.add_parser(command, help=text)
        sub.add_argument("scenario", choices=SCENARIOS)
        sub.add_argument("folder", type=Path, help="holds project/ and run.jsonl")
        sub.add_argument("--ref", default="HEAD", help="the branch to score, if it isn't checked out")
        if command == "run":
            sub.add_argument("--model", help="default: your Claude Code default")
    args = parser.parse_args()
    folder = args.folder.resolve()
    if args.command == "run":
        run(args.scenario, folder, args.model)
    return 0 if score(args.scenario, folder, args.ref) else 1


if __name__ == "__main__":
    sys.exit(main())
