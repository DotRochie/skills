## What it does

`implement-spec` takes a [spec](https://www.aihero.dev/ai-coding-dictionary/spec) and its [tickets](https://www.aihero.dev/ai-coding-dictionary/ticket) and lands the whole thing in one run. The orchestrating [agent](https://www.aihero.dev/ai-coding-dictionary/agent) hands each ticket to an implementer [subagent](https://www.aihero.dev/ai-coding-dictionary/subagent) working in its own git worktree, has a separate reviewer check it with [code-review](https://aihero.dev/skills-code-review), and merges it into a single **integration branch**. Once every ticket has landed, it reviews the whole branch the same way and resolves the tickets. Every ticket ends up with **Implementation notes** written by the implementer that built it.

It reads the tickets as a **task graph**, not a list. Blocking edges decide what can start, so at any moment there is a **frontier** of tickets whose blockers have all landed, and every ticket on the frontier runs at once. That is the difference from working the tickets one by one. The graph's shape sets the pace, not the tickets' order on the tracker.

## When to reach for it

You invoke this by typing `/implement-spec`, and the agent won't reach for it on its own.

| Your situation | Reach for |
| --- | --- |
| A spec, split into tickets with blocking edges, that you want landed in one run | `/implement-spec` |
| One ticket at a time, in your own [context window](https://www.aihero.dev/ai-coding-dictionary/context-window), [clearing](https://www.aihero.dev/ai-coding-dictionary/clearing) between tickets | [implement](https://aihero.dev/skills-implement) |
| A spec that isn't split into tickets yet | [to-tickets](https://aihero.dev/skills-to-tickets) first |
| A small piece of work with no real graph to it | [implement](https://aihero.dev/skills-implement) directly |

## Prerequisites

- **An issue tracker.** The skill reads the tickets from, and resolves them on, the tracker [setup-matt-pocock-skills](https://aihero.dev/skills-setup-matt-pocock-skills) configured. If none has been configured, it stops and tells you to run that first rather than guessing.
- **Tickets with blocking edges**, as [to-tickets](https://aihero.dev/skills-to-tickets) writes them. Without edges the graph is flat and every ticket starts at once.
- **A [harness](https://www.aihero.dev/ai-coding-dictionary/harness) that runs subagents in the background and gives each one a git worktree.** The skill exists to run tickets at the same time, so on a harness that runs subagents one at a time, it is only a slower `implement`.

## The integration branch

Everything lands on one branch. Each implementer:

1. confirms its worktree is based on the integration branch before it starts,
2. builds its ticket with [tdd](https://aihero.dev/skills-tdd), red-green one slice at a time,
3. merges the integration branch tip into its own branch before reporting done, so landing it is a fast-forward.

Work lands only if its ticket has complete Implementation notes and has been through its own review. Without the notes the ticket isn't finished, and it goes back to its implementer. Work from an implementer that stopped to report a problem isn't merged either: it waits on its own branch.

The tracker decides whether a pull request exists at all. If your tracker closes work through PRs, or you ask for one, the skill opens a draft PR after the first merge. Once every ticket has landed, it rewrites the PR body, comments the code review's reports on the PR and marks it ready, and the tickets stay open until the PR merges. The merge won't close them if they are local markdown files or the PR targets a branch other than the default, so the final report lists the ones you need to close yourself. Otherwise the run stops on the integration branch with every ticket resolved the way your tracker closes work, which works fully offline against a local markdown tracker.

Implementers talk to the orchestrator through [context pointers](https://www.aihero.dev/ai-coding-dictionary/context-pointer) (the spec, the ticket, shared exploration notes, earlier commits) rather than pasted summaries. This keeps each subagent's prompt small and leaves room in the orchestrator's window for the graph.

## Two rounds of review

| Review | When | What it compares |
| --- | --- | --- |
| **Ticket review** | After an implementer reports done, before its work is merged or goes live | That ticket's changes against that ticket |
| **Final review** | Once every ticket has landed | The whole integration branch against the spec |

A fresh subagent runs the ticket review, never the implementer that wrote the code. The implementer fixes what it finds and adds it to the ticket's notes, then the same reviewer checks those fixes and nothing else. So a mistake is caught before other tickets are built on it. The final review looks for what no single ticket shows, such as two tickets that don't fit together.

## Implementation notes

An implementer knows why it built a ticket the way it did, and that knowledge disappears when the subagent finishes. The **Implementation notes** keep it on the ticket, with the same contents and timing as the notes [implement](https://aihero.dev/skills-implement) leaves: started before the code, edited in place, and complete before the implementer reports done.

There is one set per ticket: a single comment on a hosted tracker such as GitHub, or an `## Implementation notes` section in a local markdown ticket. A local ticket file is edited on the implementer's own branch, so its notes reach the integration branch when the work merges. It commits its first note straight away, so if it dies, a replacement picks up its branch and its notes. Fixes made after either review are added to the notes of the tickets they affect, and only then are the tickets resolved. The notes are also the closing explanation, so there is no second write-up.

## Stop and ask

A run doesn't improvise when a ticket is wrong. An implementer whose ticket needs an operator action, contradicts the code or can't be built as written stops, puts what it found in the notes, and reports it with options. The orchestrator then decides whose call it is:

| What was found | Who decides |
| --- | --- |
| An operator action: credentials, a dashboard, anything irreversible or outside the repo | You |
| A deviation that changes the spec's behaviour, its scope or a recorded decision | You |
| Something that makes another ticket wrong | You |
| A small choice, such as file layout or naming | The run, which lists it in the final report |

The subagent that fixes the review findings follows the same rule: it reports a finding that isn't its call, and fixes the rest.

Only the affected ticket and the tickets it blocks wait for your answer, even if the affected one is already being built or merged. The rest are built and reviewed, and the report ends with the open questions. Without a PR those finished tickets are also resolved. With one, they stay open and the PR stays a draft.

What happens next depends on your answer:

| Your answer | What the run does |
| --- | --- |
| How to build it | Records the answer on the ticket and corrects the spec first, then continues from the stopped implementer's branch and notes, and reviews the new work |
| Drop it | Closes the ticket as `wontfix` with the reason, and takes it out of any PR. The tickets it blocked are built if they still make sense without it, and otherwise you are asked about them |

## Common questions

**How is this different from running `/implement` on each ticket myself?**

This is the question the skill exists to answer. Before it shipped, people kept building their own versions, and one user described the need: they wanted "subagents implement the tickets" instead of having "to individually create new session and tell them to implement a ticket one by one, when a spec may contain over 5 tickets." With `implement` you are the dispatcher: one [session](https://www.aihero.dev/ai-coding-dictionary/session) per ticket, clearing in between, and keeping track yourself of which tickets are unblocked. `implement-spec` hands that job to one orchestrating session. The price is that you no longer read each ticket's work as it lands; you review the integration branch at the end. To start a run, clear the context and type `/implement-spec` with a pointer to the spec (an issue number or a file path). For a small change with no real graph, skip it and use `implement` directly.

**Does it need GitHub? I want it to stop at the branch.**

No, not any more. One user who liked the in-progress version had exactly this complaint: "it creates a PR at the end, which requires an online repository like GitHub. I wish it could do the same work offline and stop at the branch where all the work is merged." The run now ends on the integration branch. A PR opens only when the configured tracker closes work through PRs or you ask for one, so on a local markdown tracker the run ends with the work merged on the branch and every ticket resolved, apart from any waiting on a question for you.

**Its review and fix loop ran for hours, or kept "fixing" tickets that hadn't been built yet.**

Both happen when `code-review` compares the code against the whole spec before every ticket has landed. Each unbuilt ticket then reads as a failure, the agent builds it, and that triggers another review. The ticket reviews avoid this by using the ticket alone as the spec, and by checking the fixes once instead of reviewing again. A run with tickets waiting for your answer reviews what it could finish, tells the reviewers which tickets are missing, and reviews the rest once you have answered.

For the final review, the skill runs `code-review` once and sends every finding to one fix subagent, but it doesn't yet say when to stop after that fix. One user reported a five-ticket feature where "the review and fix loop took roughly four hours". If you see a second broad review start, tell it to run focused checks for the fixed findings and stop. Expect it to find real problems even though each ticket was reviewed. The run's output is a draft that the final review completes, not something to ship on its own.

**Does it drive tdd like implement does?**

It does now, though it didn't at first. Users running the in-progress version noticed that "the implementer subagents don't inherit the /tdd directive", so red-green stopped as soon as they scaled up from one ticket to a whole spec. Each implementer now builds its ticket with `tdd`. There is still no step where you agree seams interactively, as there is in an `implement` session, so name the seams in the spec or the tickets if you want them pinned.

**Two implementers running in parallel collided on the same file, or picked different names for the same thing.**

Worktrees don't remove collisions; they postpone them to merge time. A blocking edge written from ticket text is a guess about which files each ticket will touch, and two tickets on "different parts of the codebase" still share a message catalogue, a config registry, or a type. Each implementer sees only its own ticket and the shared notes, never the other's work in progress, so one user's web and mobile tickets added the same string as `blockedSince` and `blockedOn`. When two frontier tickets touch one shared file, either add a blocking edge between them so they run one after the other, or have the exploration notes fix the exact names each ticket adds.

**Blocked tickets never start, even after their blocker has merged.**

This is a known problem on GitHub. The tracker's blocked-by count only drops when a blocker *closes*, and tickets typically close when the PR merges, which is the end of the run. The tracker is the right source for the starting graph but a stale one mid-run. Tell the orchestrator to track which tickets have merged into the integration branch itself and compute the frontier from that.

**Does this replace Sandcastle or an AFK script?**

No. People ask because the skills now reach into implementation: "is Sandcastle still relevant? Your skills now seem to be able to handle implementation as well." `implement-spec` puts an agent in charge of orchestration inside one harness session, which needs no infrastructure and lets you watch and steer. For work that is truly [AFK](https://www.aihero.dev/ai-coding-dictionary/afk), a deterministic loop ([Sandcastle](https://github.com/mattpocock/sandcastle), a shell script, a CI job) is faster, cheaper, and more reliable, because no agent makes the orchestration decisions.

**A ticket's key test was skipped inside its worktree, and it reported green.**

A worktree holds only what git tracks. Tests that read gitignored fixtures, local databases, or credentials can silently skip there. For a ticket whose verification depends on untracked material, tell the orchestrator to run it in the main checkout instead.

## It's working if

- Several implementers are running at once whenever the graph allows, not one after another.
- A ticket starts as soon as its last blocker lands on the integration branch, not when the whole run ends.
- Every ticket's trace shows `tdd` running, with a failing test before the code.
- Each ticket has Implementation notes before its work is merged, and any fix made after a review is added to them.
- Every ticket was reviewed by a subagent that didn't build it, before its work was merged, and the whole branch was reviewed once at the end.
- Merges into the integration branch are fast-forwards, not conflict resolutions.
- A ticket that is wrong comes back to you as a question with options, while unrelated tickets still finish.
- The run ends on one branch, with a PR only if your tracker wanted one. Every ticket is resolved, dropped by you, waiting on a question it asked you, or open until the PR merges.

## Where it fits

`implement-spec` is the build step of the main chain, as the parallel alternative to running [implement](https://aihero.dev/skills-implement) once per ticket:

```txt
grill-with-docs → to-spec → to-tickets → implement-spec → retro
```

Its neighbours are [to-tickets](https://aihero.dev/skills-to-tickets), which declares the blocking edges it reads as a task graph, and [code-review](https://aihero.dev/skills-code-review), which it runs on each ticket before merging it, and over the integration branch before closing out. [ask-matt](https://aihero.dev/skills-ask-matt) is the router over the whole set when you are not sure which flow you are in.
