# Commit notes: durable agent context

Read this file before creating any Git commit. Every commit you create, including a trivial or automation-generated commit, requires an attached note. If a tool creates multiple commits, account for every one.

## Before changing tracked code

Read relevant history with `git log --show-notes` or `git notes show <commit>`. Notes may explain intentional constraints, rejected approaches, or unfinished work. Use `git blame` and the related history before removing or substantially changing behavior.

Notes refs are not normally fetched by a default clone. If expected notes are missing, check the repository's notes-fetch convention and configured remote refspecs. When fetching is in scope, inspect the remote notes ref and fetch it into a separate task-specific local ref before reconciling it with local notes. Do not overwrite unpublished local notes or install global refspec changes just to inspect history.

## Message and note serve different readers

The commit message explains why the change exists for a human scanning the log. Include the Beads ID when applicable.

The note briefs a future agent with no conversation context. Be extremely detailed about the process and anything the diff does not explain. Its length should match the complexity of the work, but even a trivial commit needs every section. Preserve mistakes, exact errors, and failed approaches honestly. Redact secrets and sensitive personal data, not engineering mistakes. For public repositories, use repository-relative file paths and omit private transcripts, internal hostnames, and personal filesystem paths.

## Required sections

Use all seven section names below. Write "None" when a section has no entries; do not omit it because nothing interesting happened.

### Conversation

Record the user's request, how it evolved, clarifications, constraints, intended outcome, and relevant Beads/task IDs. Explain important distinctions between literal wording and clarified intent. Summarize the relevant conversation in enough detail to explain the decisions without copying private transcripts.

### Actions

Record files and relevant line numbers, commands and tools used, implementation choices, tests and exact outcomes. Include the sequence of relevant reads, searches, edits, and verification so another agent can reconstruct the work without relying on a previous chat.

### Errors & Mistakes

Record what failed, what was misunderstood, and what had to be retried. Include actual error messages, stack traces, or relevant output, with sensitive values redacted. Do not soften mistakes or replace useful failure details with vague summaries.

### Dead Ends

Record rejected or abandoned approaches, what was tried, and why it failed or was not selected. Include promising approaches that were dropped so another agent does not repeat them without new evidence.

### Hints for Future Agents

Record fragile areas, non-obvious constraints, operational gotchas, intentional oddities, and verification or rollback advice. Explain anything that looks wrong but is intentional.

### Codebase Discoveries

Record new facts about the codebase, implicit dependencies, undocumented conventions, and surprising behavior. Distinguish confirmed facts from hypotheses.

### Open Questions

Record unresolved questions, deferred decisions, verification gaps, remaining work, and the next useful action. Write "None" when there is nothing unresolved.

## Attach and verify

Use the available file-editing tool to prepare the note in a task-specific temporary file. Use these exact headings in that file:

```markdown
## Conversation
## Actions
## Errors & Mistakes
## Dead Ends
## Hints for Future Agents
## Codebase Discoveries
## Open Questions
```

After the authorized commit, attach the prepared note to that exact commit. Replace the placeholders and quote the file path for the active shell:

```sh
git notes add -F "<prepared-note-file>" <commit-sha>
git notes show <commit-sha>
```

Verify the note exists and contains all seven sections with their content. Do not overwrite an existing note. Read and append a correction with `git notes append` when appropriate. If a note cannot be attached, report the failure and do not claim the commit workflow is complete.

For an authorized push, push the notes ref to the same intended remote as the commits:

```sh
git push <remote> refs/notes/commits
```

If concurrent notes cause a rejection, inspect and reconcile the histories without force-overwriting other agents' notes. Report unresolved sync failures. Writing notes does not independently authorize a Git push.
