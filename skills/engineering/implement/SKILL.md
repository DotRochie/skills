---
name: implement
description: "Implement a piece of work based on a spec or set of tickets."
disable-model-invocation: true
---

Implement the work described by the user in the spec or tickets.

If the user passes a ticket reference, fetch it (and its spec, if any) from the issue tracker and state its title before starting. If the reference is ambiguous, ask.

Before you change behaviour, call the Skill tool with "tdd".

Run typechecking regularly, single test files regularly, and the full test suite once at the end.

Once done, commit your work to the current branch.

Then call the Skill tool with "code-review" to review all commits made in this session. Commit any fixes on top.

<!-- fork -->
## Implementation notes

When the work has a ticket, keep **Implementation notes** on it: one comment on a hosted tracker, or one `## Implementation notes` section in a local markdown ticket. Start the notes before you change any code. Edit that one comment or section, rather than adding another, at each design choice, problem or deviation, and bring it up to date before each commit, so the record survives if you stop partway.

Before you report done, the notes cover:

- what was built, with its commits
- design choices and why
- problems found and how they were solved
- deviations from the ticket
- how it was tested
- anything left to follow up

Link to an ADR instead of repeating it. The notes hold the smaller decisions that don't merit one.

After the code review, add its fixes to the notes, then mark the ticket done the way the issue tracker closes work. The notes are the closing explanation, so post no other. On a local tracker, commit the final notes and status.

If there is a PR, leave the ticket open until it merges. If the merge won't close it (a local tracker, or a PR into a non-default branch), tell the user to close it then.

Several tickets each get their own notes. A spec with no tickets is treated as the ticket. Work with neither, such as a plan agreed in the conversation, has no notes and nothing to close.
<!-- /fork -->
