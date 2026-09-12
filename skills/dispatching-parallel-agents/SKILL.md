---
name: dispatching-parallel-agents
description: Coordinate two or more independent engineering tasks with native agents, explicit ownership, and one integration lead.
---

# Dispatching parallel agents

Adapted from [Superpowers](https://github.com/obra/superpowers) for Codex, Claude Code, and Beads.

## Decide whether to split

Use native subagents when concrete tasks can progress independently while the lead does useful work, and delegation is available and authorized. Keep tightly coupled tasks sequential. Choose the smallest useful team: one independent reviewer may be enough; two workers fit two independent implementation tasks. Stay within the runtime and applicable instructions' worker limits. If no project limit is defined, default to at most three workers; a larger team requires an explicit user choice.

If the repository uses Beads, use `beads-coordination` when installed and record claims, dependencies, and ownership there. Follow the repository's documented Beads workflow if that skill is unavailable. Beads is the task graph; native agent tools perform delegation.

## Give each worker a contract

Provide the task/bead ID, bounded objective, relevant instructions and raw evidence, input/output contract, writable files or worktree, dependencies, and verification required. State whether the task is read-only. Workers must preserve others' work and must not spawn more agents, commit, or publish unless delegated that authority.

Use minimal self-contained context. A fresh reviewer should see the diff, requirements, and relevant code without being primed with the implementer's desired verdict.

## Prevent interference

- Use disjoint file ownership; isolate parallel writers in worktrees when useful. Shared interfaces should be agreed before dependent implementation.
- Serialize shared manifests, lockfiles, migrations, generated files, branch integration, and other shared resources.
- Worktrees do not isolate external services, ports, credentials, databases, or Beads storage. Assign separate resources or serialize their use.
- If the Beads backend is single-writer or uncertain, the lead alone updates the task graph; workers report status to the lead. Concurrent writes require a supported shared backend.
- Use the delegation and messaging tools actually available. Do not invent team APIs or require a Codex MCP bridge.
- Inherit the selected model unless the user or project workflow authorizes a different available model. Do not hardcode stale model aliases or silently switch providers.

## Integrate once

Collect changes, tests run, results, risks, and unresolved questions. Inspect actual diffs, resolve conflicts deliberately, then run verification on the integrated state. Have an independent agent review consequential changes when available and authorized; otherwise disclose that limitation.

Reuse workers for related follow-ups when their context remains helpful; retire completed workers. Do not recursively dispatch the same work, poll without need, or repeat review rounds without new evidence.
