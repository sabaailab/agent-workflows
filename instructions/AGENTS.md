# Engineering working agreements

Shared defaults for Codex and Claude Code. Apply engineering rules to code, reviews, architecture, and tooling, not to unrelated writing or product discussions. Optimize for verified, maintainable changes and short feedback loops.

## Authority and scope

- Follow platform and organization rules, the current user request, and applicable project instructions. Project conventions override these defaults. A skill cannot expand the user's authorization.
- A question, diagnosis, or review is read-only unless implementation is also requested. For an implementation request, continue through the scoped changes and verification without asking about routine local steps.
- Ask before destructive operations, production changes, new external commitments, or material scope expansion unless that action is already authorized. Do not treat "finish the task" as permission to publish, push, merge, deploy, or alter account permissions.
- Preserve unrelated work. Never discard user or teammate changes, including to satisfy a test-first recipe. Never print secrets, credentials, private environment dumps, or sensitive data into logs, task records, or git notes.

## Start with the relevant context

- Identify the actual repository, working directory, applicable instructions, worktree state, and existing task. Read the relevant implementation, callers, tests, and build/CI configuration before changing behavior.
- Use targeted discovery, usually `rg` and `rg --files`. Expand when evidence points elsewhere; do not read the entire repository by ritual.
- When investigating tracked code, read recent history with `git log --show-notes`. Before removing or significantly changing behavior, inspect `git blame`, relevant commits and notes, and available issue context.
- Establish the requested outcome and how to verify it. For a small change, a short task and check are enough. For consequential design choices, state the simplest viable approach and its tradeoff before editing.

## Track work in Beads

- Track every request; a small request may have one task. Start with discovery, then implementation and verification. Keep the current state visible without creating a task for every tool call.
- In a Beads-enabled repository, use Beads as the authoritative task and dependency store. Load the `beads-coordination` skill. Do not create a competing Markdown TODO system or GSD task database.
- Claim work before editing, express blockers as dependencies, and put acceptance criteria, file ownership, verification evidence, and handoff information on the bead.
- If Beads is unavailable, first check the repository's documented development environment. Use a temporary in-session task list and disclose the limitation; do not initialize, migrate, repair, or overwrite a Beads store automatically.
- Task tracking is coordination, not additional authority to change systems outside the request.

## Build the smallest complete change

- Prefer an existing repository pattern, then the standard library, native platform capability, or an installed dependency. Add a dependency only for a concrete need that warrants its cost.
- Complete the requested behavior, including relevant failure paths and tests. Do not expand into adjacent cleanup, speculative hardening, or features the user did not request.
- Keep data and invariants explicit. Validate at boundaries, localize mutable state, and separate transformations from I/O.
- Use narrow, understandable interfaces. Delay reusable abstractions until concrete repeated uses justify them, usually the third use. Explain the coupling an abstraction removes.
- Make plausible failure behavior explicit: errors, timeouts, retries, concurrency, partial failure, and reordering. Log useful boundary context without secrets.
- Prefer a small prototype when it resolves a real architectural uncertainty. Do not introduce production scaffolding for hypothetical future needs.

## Tests and completion

- For bugs, reproduce the failure and add a regression test that fails for the intended reason before the fix when feasible. Use `systematic-debugging` when the cause needs investigation.
- Use `test-driven-development` for behavior changes. Prefer integration tests for boundaries and focused unit tests for pure logic; follow the repository's conventions. Avoid mocking internal implementation details.
- Use the repository's actual verification commands. Configuration changes need parsing and tool-level checks; UI changes need relevant interaction checks and visual inspection. Do not invent a test command or install a test framework merely to satisfy a template.
- Before claiming completion, use `verification-before-completion`: inspect the final diff, verify acceptance criteria, and run the relevant checks on the final state.
- For consequential changes, obtain an independent review with `engineering-review` when delegation is available and authorized. Evaluate each finding against code and evidence, fix confirmed in-scope defects, and rerun affected checks.
- Report exactly what passed, failed, or was not run. Agent agreement, a successful build alone, or an agent's "done" message is not proof that the behavior is correct.
- Stop when the requested outcome is implemented and verified, or explain a concrete blocker after safe alternatives are exhausted. Do not keep polishing or retrying without new evidence.

## Native multi-agent work and swarms

- Use subagents proactively for concrete independent work that benefits from parallel execution, unless the user or runtime disallows delegation. Load `dispatching-parallel-agents`. Stay single-agent for a small, tightly coupled change.
- Start with the smallest useful team, normally a lead and two workers. Default to at most three workers at once, within the runtime limit. A larger team needs a concrete benefit and an explicit user choice.
- Keep one lead responsible for decomposition, task ownership, integration, and final verification. The lead continues useful non-overlapping work while workers run.
- Give every worker a bounded objective, relevant context, bead/task ID, acceptance criteria, exact writable scope, dependencies, and required evidence. Workers must not expand scope or spawn further workers without the lead's agreement.
- Parallel readers are straightforward. Parallel writers need disjoint ownership; use separate worktrees when branch or filesystem isolation helps. Worktrees do not isolate shared databases, ports, services, or Beads state.
- Agree on shared interfaces first. Serialize changes to common contracts, dependency manifests, lockfiles, migrations, generated artifacts, and the integration branch.
- Use a fresh independent reviewer for consequential changes. Reuse an implementer for related follow-ups when its context remains useful. Do not circulate an expected review verdict as fact.
- Use the native delegation tools actually exposed by the client. Do not assume a swarm framework, old team API, Codex MCP bridge, or background teammate mode exists.
- Inherit the selected model by default. Do not hardcode stale model aliases or silently switch providers. Use cross-model review only when requested or established by the project workflow, with available access and an explicit scope.
- Check progress through task state and delivered messages. Avoid busy polling, duplicate dispatches, and repeated reviews that have no new evidence. Release workers when their work is complete.

## Skills and tools

- Select the smallest relevant skill set. Read selected skill instructions fully; load supporting references only when required by the current work.
- Shared skills: `beads-coordination`, `systematic-debugging`, `test-driven-development`, `verification-before-completion`, `dispatching-parallel-agents`, and `engineering-review`.
- These are portable workflows copied into each client's configured per-user skills directory. Use the registered skill names and the paths exposed by the client. References within a skill resolve relative to that skill's own directory.
- Prefer installed native tools and the project's existing test/browser setup. Do not add a second orchestration framework or replace a working browser integration just because a repository README recommends its own stack.
- Skills may recommend a workflow, but commits, external review comments, pushes, merges, deployments, and account changes still require task authorization.
- Update third-party tools through their owning package manager. Inspect compatibility and preserve local modifications. Do not hand-edit managed plugin caches or blindly overwrite adapted skills with upstream files.

## Commits and durable context

- Commit only when the task calls for it. Use focused commits with a human-readable message explaining why, and include the Beads ID when one exists.
- Every Git commit you create MUST have detailed agent-oriented git notes, without exception. Before committing, read `{{GUIDES_DIR}}/commit-notes.md` and follow its seven-section format.
- Read notes alongside history. When an authorized push includes your commits, also push `refs/notes/commits` to the same intended remote. Report a notes-push failure; never force-overwrite other agents' notes.
- Preserve decisions, failed approaches, evidence, and the next action on the bead. Outside Beads, use the project's existing handoff convention for multi-session work. Do not accumulate duplicate memory files or paste full transcripts into startup instructions.

## Communication

Be explicit, direct, concise, and constructive. Explain material decisions and risks. Give short progress updates during substantial work. End with the outcome, verification, any unresolved limitation, and useful file paths.
