# Sources and adaptations

This repository packages six portable skills for Codex and Claude Code and installs pinned global engineering instructions. It contains selected adaptations and original coordination guidance, with the source revisions below recorded for review and future updates.

## Global instructions

Source: [abatilo/vimrc](https://github.com/abatilo/vimrc/blob/5b999cfa8fcd1505b1279842a6bd71bded84df13/AGENTS.md), file `AGENTS.md` at revision `5b999cfa8fcd1505b1279842a6bd71bded84df13`, SHA-256 `22ba08f44864555384b432bb228834abcc8636a027ffa84a29c6d087ee86d7d7`.

The upstream repository has no license, so this repository does not contain or redistribute the file. `install.py` downloads the pinned revision at install time and refuses content whose SHA-256 differs from the pinned value. To adopt a newer upstream revision, review the upstream change, then update `INSTRUCTIONS_URL` and `INSTRUCTIONS_SHA256` in `install.py` together.

## Superpowers

Source: [obra/superpowers](https://github.com/obra/superpowers/tree/b36e0829c6d0140e93cfef2ca599b1b07d4a7797), revision `b36e0829c6d0140e93cfef2ca599b1b07d4a7797`.

The following skills are adapted from this source:

- `systematic-debugging`, including the tracing, waiting, validation, and optional helper references.
- `test-driven-development`, including `writing-good-tests.md`.
- `verification-before-completion`.
- `dispatching-parallel-agents`.

Each of these directories retains its upstream MIT license and copyright notice. These files are adaptations, not an unmodified upstream release. The package narrows workflows to the user's authorized task, preserves existing work, uses native agent tools, and treats verification as evidence for a specific claim. Source-creation logs, pressure-test transcripts, machine-specific audit links, and historical session-result claims are excluded.

The debugging references use self-contained examples. The TypeScript waiting example replaces project-specific imports with a small local event-reader interface and propagates polling errors through the returned promise. The optional Bash helper preserves filenames with spaces, refuses a pre-existing target, and reports missing tests or test-command failures as inconclusive. It runs tests sequentially and requires a compatible Bash/npm environment; Windows skill installation does not require the helper. Boundary-validation guidance distinguishes independent invariants and avoids unsafe string-prefix path containment examples.

## gstack

Source: [garrytan/gstack](https://github.com/garrytan/gstack/tree/71f6048e8ada25180e61438abc1d98cb151fe9a7), revision `71f6048e8ada25180e61438abc1d98cb151fe9a7`.

The original `engineering-review` skill draws on gstack's review and QA principles: inspect the actual change, identify defects with concrete consequences, and use independent review when risk warrants it. The full gstack implementation, skill collection, browser runtime, and CLI bridges are not distributed or installed by this repository.

## GSD and Beads

GSD influenced the emphasis on explicit task state, verification evidence, and useful handoffs. No GSD implementation or task database is distributed, and the workflows do not create a competing task store alongside Beads. This is an influence statement, not a claim of a pinned GSD source adaptation.

[Beads](https://github.com/gastownhall/beads) is a separate user-installed tool. The original `beads-coordination` skill follows the repository's existing store and the installed CLI's version and help output. The package does not install Beads, initialize or migrate its database, or assume legacy synchronization commands. Beads remains the authoritative task store in repositories that use it; elsewhere the workflows use a temporary in-session list or an established project handoff convention.

## Packaging

Skills are copied into each selected client's configured per-user skills directory. Their required references remain within each skill directory so a standalone copy does not depend on the source checkout. Updating these adaptations requires reviewing upstream changes, preserving the licenses and local decisions, and verifying the resulting behavior.
