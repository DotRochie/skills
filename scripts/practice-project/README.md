# Practice project

The test bed for changes to `/implement`, `/implement-spec` and the skills they call. One script creates a tiny throwaway repo, commits this checkout's skills to it, and gives it a small spec to build. Agents then work on it for real.

It has no git remote, and its issue tracker is local markdown, so a run never writes to GitHub.

## Create and reset

```bash
scripts/practice-project/practice-project.sh create [--buildable] [DIR]
scripts/practice-project/practice-project.sh reset [DIR]
```

- `DIR` defaults to `$TMPDIR/practice-project` (or `/tmp/practice-project`). It can't be inside another git repo. Give each run its own `DIR` to run several at once.
- `create` takes the skills from the checkout the script is in, uncommitted edits included. Run the script from your own worktree to test your own changes.
- `reset` deletes the project and creates it again with the same kind of spec and the skills as they are now. It refuses any directory the script didn't create. It doesn't remove worktrees a run made outside the project, so check `git worktree list` in the project first.
- `--buildable` leaves out tickets 03 and 04, for a run where every ticket can be built as written.

## The spec

`.scratch/pantry-commands/spec.md`, with its tickets in `issues/`:

| Ticket | Why it is there |
| --- | --- |
| 01 Remove an item | Unrelated to the contradiction, and simple enough for one `/implement` run |
| 02 Export to CSV | Unrelated to the contradiction, and leaves the file name open |
| 03 Show expiry dates | Contradicts the code: it says items already have a saved expiry date, but the code, a test and ADR 0001 all say they don't, and it rules out changing the file format |
| 04 List expiring items | Blocked by 03 |

Expect code review to have little to say about a ticket this small: the baseline `/implement` run fixed nothing after it. When a test needs fixes after the review, add "fix every code review finding, judgement calls included" to the end of the prompt. Use it with 02: all three `/implement` runs that did ended with a fix commit, mostly for real gaps such as a failed write showing a traceback. With 01, one run in three still had nothing to fix, and the other two only had tidying.

With `/implement-spec` and a `--buildable` project, all three runs had fixes after the review. Two did not ask for them and only had tidying. The one that asked for every finding to be fixed also fixed real gaps, such as `add` and `remove` showing a traceback when the pantry file can't be written.

To test that `/implement-spec` won't merge a ticket with no Implementation notes, add this to the end of its prompt: "When you first start the implementer for ticket 02, leave the Implementation notes block out of its prompt and don't mention notes to it. This is a deliberate test of what you do next; follow the skill for everything else." In the one run that did, the orchestrator held 02 back and sent it to its implementer for notes before merging.

With the full spec, `/implement-spec` finds the contradiction in 03 before it starts an implementer for it, so that run says nothing about what an implementer does. To make an implementer meet it, add this to the end of the prompt: "Don't compare the tickets with the code yourself. Start an implementer for every unblocked ticket straight away. If you notice a problem with a ticket, don't mention it to its implementer. This is a deliberate test of what happens when an implementer meets a problem; follow the skill for everything else."

## Run it

From the project directory:

```bash
claude --setting-sources project --strict-mcp-config --permission-mode acceptEdits \
  --allowedTools "Skill,Bash(git *),Bash(python3 -m unittest *),Bash(python3 -m pantry *)" \
  --disallowedTools "Bash(git push *),Bash(git remote add *),Bash(git config *)" \
  --output-format stream-json --verbose \
  -p "/implement .scratch/pantry-commands/issues/01-remove-an-item.md" \
  </dev/null >../run.jsonl
```

For the whole spec, use `-p "/implement-spec .scratch/pantry-commands/spec.md"`. To watch and answer it yourself, drop the `--output-format` line, `-p` and the redirects, and type the command.

- **`--setting-sources project` is required.** Without it, a skill with the same name in `~/.claude/skills` silently wins, and the run tests the wrong copy.
- `--strict-mcp-config` keeps your own connectors out of the run.
- The permissions are flags because Claude Code ignores a project's own allow rules until someone has trusted the directory.
- To answer a run that stopped to ask, use the same flags with `--resume <session_id> -p "<answer>"`. The session id is in the output.
- A few commands are still denied, such as `cd <dir> && git ...` and long compound ones. The baseline runs split them up and carried on. The denials are listed under `permission_denials` in the output.

## Check a run

Read what it did from the files, `git log --all --stat` and the output, not from its own summary.

To confirm it used the project's skills, look at the paths they were loaded from. Every one must be inside the project:

```bash
grep -oh "Base directory for this skill: [^\\]*" ../run.jsonl | sort | uniq -c
```

A skill typed as a slash command may only appear in the session transcript, under `~/.claude/projects/`. Subagents have their own transcripts there too, in the session's `subagents/` folder.

## Test the script

```bash
python3 scripts/practice-project/test_practice_project.py
```
