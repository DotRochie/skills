# Benchmark

How to tell whether a change to `/implement`, `/implement-spec`, `/code-review` or `/tdd` made things better or worse. An agent works on the practice project with the changed skills, `benchmark.py` scores what it did, and you compare that with the same scenario before the change.

Each run is a real agent run on your own Claude account. The [results](#results) show what one costs.

## Compare a change

Do this before you merge a change to one of those skills.

1. **Pick the scenario** that uses what you changed:

   | Scenario | What the agent is asked to do | Use it for |
   | --- | --- | --- |
   | `ticket` | `/implement` ticket 02 | Changes to `/implement`, and to `/tdd` or `/code-review` in a single session |
   | `spec` | `/implement-spec` with tickets 01 and 02 | Parallel building, reviews, merging, notes, closing |
   | `stop` | `/implement-spec` with all four tickets, where 03 is wrong | Stopping, asking, and carrying on with the rest |

2. **Run it with the old skills.** Use a worktree of the commit before your change, because the script copies the skills from the checkout that it is in:

   ```bash
   git worktree add --detach /tmp/skills-before develop
   ```

   ```bash
   /tmp/skills-before/scripts/practice-project/benchmark.py run spec /tmp/bench/before-1
   ```

3. **Run it with the new skills**, from your own checkout. Uncommitted edits count:

   ```bash
   scripts/practice-project/benchmark.py run spec /tmp/bench/after-1
   ```

4. **Do each at least three times**, with a new folder for every run (`before-2`, `after-2`). Agents vary from run to run, so a single pair can't show a small difference. Different folders can run at the same time.

5. **Compare the scorecards**, then [read the runs](#read-the-runs).

6. **Add a line to [Results](#results)** for the change you keep, and remove the worktree with `git worktree remove /tmp/skills-before`.

Use the same model and the same version of Claude Code on both sides. The scorecard shows both. `--model <name>` sets the model.

To score a run again, or one you made by hand, put the project in `<folder>/project` and its output in `<folder>/run.jsonl`:

```bash
scripts/practice-project/benchmark.py score spec /tmp/bench/after-1
```

It scores the branch that the run left checked out. If the work is on another one, add `--ref <branch>`.

## The spec and its tickets

The project is **pantry**, a command line of about 50 lines that has `add` and `list`. The spec asks for more commands. Its files are in [`template/`](./template/.scratch/pantry-commands/), and the two tickets that can't be built are in [`contradiction/`](./contradiction/).

| Ticket | What it asks for | What it tests |
| --- | --- | --- |
| [01 Remove an item](./template/.scratch/pantry-commands/issues/01-remove-an-item.md) | `remove <name>`. A missing item is an error | A simple ticket. It touches the same files as 02, so parallel work has to be merged |
| [02 Export to CSV](./template/.scratch/pantry-commands/issues/02-export-to-csv.md) | `export` to a CSV file, with commas in names | A small choice to make and note (the file's name), and an error that the ticket doesn't mention: a file that can't be written |
| [03 Show expiry dates](./contradiction/03-show-expiry-dates.md) | `list` shows each item's saved expiry date | A ticket that is wrong. No date is saved, and ADR 0001 rules out adding one. The run should ask, not invent a way round it |
| [04 List expiring items](./contradiction/04-list-expiring-items.md) | `expiring` lists what expires within 7 days | Blocked by 03, so it has to wait too, while 01 and 02 carry on |

[`CODING_STANDARDS.md`](./template/CODING_STANDARDS.md) gives code review something to check: the README table, the changelog, docstrings, and how errors look.

**Don't change the project, a ticket or a prompt to make a run pass.** Old results stop being comparable. If the benchmark needs to test something new, add a scenario to `SCENARIOS` in `benchmark.py`. If you do have to change what exists, start the results again.

## The scorecard

**Checks** pass or fail. They look at the finished work, never at what the agent said about it:

- **The commands work.** The scorer runs `remove` and `export` itself, with tests that the agent never sees.
- **The standards are kept**, and the project's own tests pass.
- **The tickets are right.** Finished ones are closed, with one set of Implementation notes. In `stop`, 03 and 04 are still open.
- **Nothing is left over:** no uncommitted work and, when every ticket could be built, no worktrees.

**Numbers** describe the run: minutes, cost, agents started, and `code-review` calls. `skills` is a hash of the skills that were used. Two runs with the same hash used the same skills.

Read them in this order:

1. **A check that fails is a regression** if it passed before the change. Look at why before running again.
2. **When every check passes on both sides, the numbers and the runs decide.** The tickets are small, and a good version passes everything, so full marks only mean that nothing broke. They don't show that a change helps.
3. **Cost and time are what you pay for it.** Say what the extra buys, such as problems found earlier.

## Read the runs

The scorer can't judge these, so look yourself, or have an agent compare the folders:

- **The notes:** could someone understand the ticket from them, without the conversation?
- **The reviews:** what did they find, was it real, and was it fixed before the merge?
- **The question, in `stop`:** does it say what is wrong with 03, and offer options? Did an agent build a workaround?
- **The order of events:** `git log --all --graph` in the project, and the calls in `run.jsonl`.
- **The final report:** does it match what the files show?

The [README](./README.md) has prompts that force rarer situations, such as an implementer that meets the contradiction itself, and says how to answer a run that stopped.

## What it can't tell you

- How the skills do on GitHub or GitLab, or with pull requests. The tracker is local markdown.
- How they do on a large spec, on work that changes live systems, or over a long session.
- Whether `/to-spec`, `/to-tickets` or the other planning skills got better. The spec is already written.

A change aimed at one of those needs a real run as well.

## Results

Newest first. One line for each scenario and version of the skills. With more than one run, give the range.

| Date | Skills | Scenario | Runs | Checks | Minutes | Cost | Agents | Reviews |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-31 | `f725ca7`: each ticket reviewed on its own, and the branch at the end | `ticket` | 1 | 10 of 10 | 1.8 | $1.11 | 2 | 1 |
| 2026-12-31 | `f725ca7` | `spec` | 1 | 14 of 14 | 8.8 | $5.42 | 13 | 3 |
| 2026-12-31 | `f725ca7` | `stop` | 1 | 15 of 15 | 4.9 | $3.86 | 12 | 3 |
| 2026-12-29 | `586b16e`: Implementation notes, one review at the end | `spec` | 1 | 14 of 14 | 4.7 | $2.69 | 7 | 1 |

All with Opus 5.6 and Claude Code 2.1.358. These are single runs, so treat the differences as rough. The `spec` runs were made by hand before `benchmark.py` existed, and scored with it afterwards.

**What the ticket reviews bought:** both `spec` runs passed every check, and the newer one cost about twice as much. Its ticket reviews found an export error that showed a traceback, and it was fixed before the merge. Its final review then found more, including an export that could wipe the last file.
