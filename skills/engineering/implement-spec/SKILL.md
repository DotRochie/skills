---
name: implement-spec
description: "Implement the result of /to-spec and /to-tickets in code."
disable-model-invocation: true
---

You have been provided a spec. This spec should have tickets associated with it, describing how to implement the spec.

The issue tracker should have been provided to you. If not, tell the user to run `/setup-matt-pocock-skills`.

The goal is the entire spec implemented on a single **integration branch**, with every ticket resolved the way the issue tracker closes work.

The tickets are not a list of steps. They are a **task graph** with blocking relationships between them. This means there is always a **frontier** of tickets which are ready to be grabbed.

Delegate all hands-on work, including debugging, to subagents, each started with a fresh context window.

Communication to and from subagents should be sparse. Communicate primarily through **context pointers**: to the spec, tickets, research notes, and previous commits. Don't duplicate information already available via pointers.

**Implementer subagents** should be run in the background where possible for maximum concurrency.

## Steps

1. Read the spec and tickets to understand the task graph.

2. (optional) Use an **exploration subagent** to conduct any exploration required by the tickets - relevant codebase files or external documentation. Ensure the exploration subagent can save files - it should save its markdown notes in a directory outside the repo, accessible by all future subagents. This lets **implementer subagents** focus on implementation rather than exploration.

3. Create the integration branch. If the issue tracker closes work through PRs, or the user asks for one, open a draft PR after the first merge in step 5 (a branch with no commits ahead of main can't open one), marked as closing the spec and tickets.

4. Use a fresh **implementer subagent** for each ticket, each in its own worktree on its own branch. Each implementer subagent:
   - confirms its worktree is based on the integration branch before starting, and resets onto it if not;
   - calls the Skill tool with `tdd` to build the ticket;
   - merges the integration branch tip into its own branch before reporting done

5. Once an **implementer subagent** completes, merge its work to the integration branch with a **merger subagent**.

6. If this changes the **frontier** of available tickets, kick off more **implementer subagents** to work on the new tickets. This allows for maximum concurrency.

7. Once all tickets are complete, call the Skill tool with `code-review` on the integration branch. Fix all issues raised by the code review in a single fresh **implementer subagent**.

8. If a draft PR exists, rewrite its body (keeping the closing references), comment the code review's reports on it and mark it ready for review. Otherwise, resolve each ticket the way the issue tracker closes work, and report the integration branch.

9. Clean up all **implementer subagent** worktrees.

<!-- fork -->
## Implementation notes

Every ticket carries **Implementation notes**, written by the implementer that builds it. Subagents can't see this file, so put this block, word for word, in the prompt of every implementer you start in step 4:

> Keep **Implementation notes** on your ticket: one comment on a hosted tracker, or one `## Implementation notes` section in a local markdown ticket (your worktree's copy, committed with your work). Start the notes before you change any code. Edit them in place at each design choice, problem or deviation, and bring them up to date before each commit, so the record survives if you stop partway.
>
> Before you report done, the notes cover:
>
> - what was built, with its commits
> - design choices and why
> - problems found and how they were solved
> - deviations from the ticket
> - how it was tested
> - anything left to follow up
>
> Link to an ADR instead of repeating it. The notes hold the smaller decisions that don't merit one.
>
> Leave the ticket open. The orchestrator marks it done.

- **Before each merge in step 5**, read the ticket's notes yourself: the comment on a hosted tracker, or the ticket file on the implementer's branch (`git show <branch>:<ticket file>`). A ticket whose notes are missing or incomplete isn't finished. Send it back to its implementer, and merge only once the notes are there.
- **In step 7**, tell the implementer fixing the review to add each fix to the existing notes of the ticket it affects.
- **In step 8**, resolve a ticket only once its notes are up to date. If there is a PR, leave the tickets open until it merges.
<!-- /fork -->
