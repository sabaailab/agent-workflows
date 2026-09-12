---
name: engineering-review
description: Review a code change for concrete correctness, security, integration, and test gaps, using independent native reviewers when risk warrants it.
---

# Engineering review

An original workflow drawing on [gstack's review and QA practices](https://github.com/garrytan/gstack/tree/71f6048e8ada25180e61438abc1d98cb151fe9a7) and Superpowers' verification principles. It does not distribute the full gstack plugin or require its browser runtime or CLI bridges.

## Establish the review boundary

Identify the requested diff/base, requirements, relevant project instructions, Beads acceptance criteria, and test results. Read the code and relevant history with git notes. Review the actual diff, including untracked files when they are part of the request.

A review request is read-only. Do not auto-fix, commit, reply to PR comments, or publish a verdict unless the user requested that action. During an implementation task, the lead can fix confirmed in-scope defects under that task's existing authority.

## Match reviewers to risk

- Small, familiar changes can receive one focused pass.
- For consequential behavior, public interfaces, security, concurrency, migrations, or shared infrastructure, use an independent native reviewer when delegation is available and authorized. Add a second specialist only for a distinct material risk.
- Give the reviewer the raw diff, requirements, and relevant context. Do not supply a desired conclusion or force agreement with the implementer.
- Stay within the runtime and applicable instructions' worker limits. If delegation is unavailable or disallowed, perform a separate review pass and disclose the lack of an independent reviewer.
- Cross-model review is optional and needs an available, authorized route. Do not assume a Codex MCP server exists or silently launch an unavailable or differently billed model.

## Look for defects with consequences

Check data invariants, boundary validation, failure and retry behavior, authorization, concurrency, compatibility, and tests that would catch a regression. For UI changes, use the existing authorized browser/testing setup to check the changed flow, relevant viewport states, console failures, and visual results.

Prefer findings with a file/line, trigger or reproduction, concrete impact, and actionable correction. Separate introduced defects from pre-existing issues and style preferences. Do not treat a missing PR description or an arbitrary file count as evidence of a production defect.

The lead verifies findings against code and tests, deduplicates them, and resolves material disagreements with evidence. Agreement between models is not proof. Avoid repeated debate without new information.

## Return a useful result

Report the highest-impact findings first, then verification gaps. If no actionable defect was found, say so with the review's limits. Distinguish "no defect found" from "safe in all conditions" or "all tests passed."

Send findings and completion status to the designated Beads/task writer. Only that authorized writer records follow-ups and closes the review task; other workers must not mutate the task store. Closing a delivered review does not imply that unresolved implementation tasks are complete.
