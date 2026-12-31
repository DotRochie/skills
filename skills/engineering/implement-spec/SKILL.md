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

> Keep **Implementation notes** on your ticket: one comment on a hosted tracker, or one `## Implementation notes` section in a local markdown ticket (your worktree's copy, with the first note committed as soon as you write it). Start the notes before you change any code. Edit that one comment or section, rather than adding another, at each design choice, problem or deviation, and bring it up to date before each commit, so the record survives if you stop partway.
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
> **Stop and report** if the ticket needs an operator action (credentials, a dashboard, anything irreversible or outside the repo), contradicts the code or a recorded decision, or can't be built as written. Record what you found in the notes, commit them, and report it with the options you see, instead of building a workaround. If you find that another ticket is wrong, report that too. Small choices, such as a file's name or place, are yours: make them and note them.
>
> Leave the ticket open. The orchestrator marks it done.

- **Before each merge in step 5**, read the ticket's notes yourself: the comment on a hosted tracker, or the ticket file on the implementer's branch (`git show <branch>:<ticket file>`). A ticket reported done with its notes missing or incomplete isn't finished. Send it back to its implementer. Once the notes are there, the ticket goes to its **Ticket review**, below.
- **In step 7**, tell the implementer fixing the review to add each fix to the existing notes of the ticket it affects. Give it the **Stop and report** paragraph too, to apply to each finding: it reports that one and fixes the rest.
- **In step 8**, resolve a ticket only once its notes are up to date. They are the closing explanation, so post no other. If there is a PR, leave the tickets open until it merges, and list in the final report any the merge won't close (a local tracker, or a PR into a non-default branch).
- **On a local tracker**, commit everything you write on a ticket or the spec to the integration branch.

## Ticket review

Every ticket is reviewed on its own before it is merged, and the whole integration branch is reviewed again in step 7. The final review sees how the tickets work together, which no ticket review can.

Once an implementer reports done and its notes are complete, start a **reviewer subagent** for that ticket, with a fresh context window. The implementer never reviews its own work. The reviewer works in the implementer's worktree and changes nothing. Tell it to call the Skill tool with `code-review`, with the integration branch as the fixed point and **that ticket alone** as the spec, so that work belonging to other tickets isn't a finding, and to report what it finds.

- **Send the findings to the ticket's implementer**, or to a new one on the same branch if it can't continue. It fixes them, applies **Stop and report** to any that need it, adds the review's findings and fixes to its notes, and merges the integration branch tip in again.
- **Then have the same reviewer check those fixes, and only those.** Don't start a second full review. If a finding is still open after that check, treat the ticket as stopped: see **Stop and ask**.
- **Merge only a reviewed ticket.** If its work goes live some other way, such as a deployment, a PR of its own or a step the user runs, the review comes before that too.
- Tickets are reviewed independently, so one ticket's review never holds up another's build, review or merge.

## Stop and ask

An implementer that stops has done its job: its report is the result. Leave its work unmerged. Its notes are on its branch, so step 9 keeps that branch and worktree until the ticket is finished or dropped.

- **Ask the user**, with options, about operator actions, about deviations that change the spec's behaviour, scope or a recorded decision, and about findings that make another ticket wrong. This covers problems you find yourself, before or after an implementer starts. Ask as soon as you know. Record a question that isn't in the ticket's notes on the ticket, so it survives a lost session.
- **Settle small things yourself**, such as file layout or naming. List them in the final report, along with the small choices in the implementers' notes.
- **Only the affected ticket and the tickets it blocks wait.** If that ticket is already being built, stop its implementer; if it is merged, leave it open. Every other ticket carries on to the end: once they are all merged, run steps 7 and 8 for them, telling the reviewers which tickets are waiting so that unbuilt work isn't a finding. Leave the waiting tickets open and any PR a draft, and end the report with the open questions.
- **Once the user answers**, first record the answer on the ticket, and correct the spec and any other ticket it changes. Only then take the waiting tickets through steps 4 to 9, reviewing the new work.
- **To continue a ticket whose implementer stopped or died**, start a new implementer in the same worktree, on the same branch. Tell it to continue from the notes there and to merge the integration branch in, instead of step 4's reset, which would wipe them.
- **To drop a ticket**, close it as `wontfix`, with the reason, and remove its closing reference from any PR. Build the tickets it blocks only if they still make sense without it; otherwise ask.
<!-- /fork -->
