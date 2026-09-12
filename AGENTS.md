# Repository instructions

This repository distributes shared engineering instructions and six portable skills for Codex and Claude Code. It must not contain credentials, personal configuration snapshots, internal company information, or machine-specific paths.

## Working on this repository

- Read relevant Git history with `git log --show-notes`. This is a new repository until its initial commit exists.
- Keep runtime dependencies to the Python standard library. Support Python 3.11 and later on macOS, Linux, and Windows.
- Test against temporary directories passed explicitly to the installer. Never change the developer's real agent configuration or repurpose HOME/CODEX_HOME to run tests.
- Run `python -m unittest discover -s tests -v` before claiming implementation is complete. CI uses the same command on all three operating systems.
- The installable instructions are `instructions/AGENTS.md`; the root file governs maintenance of this repository.
- Preserve third-party licenses and record source revisions in `UPSTREAM.md`. Adapted skills must remain self-contained after installation.
- Read `guides/commit-notes.md` before committing. Every Git commit requires the seven-section note described there. Public notes must not contain secrets, private transcripts, internal hostnames, or personal filesystem paths. Preserve actual engineering failures using repository-relative paths.
- Use native agents only for useful, bounded independent work. One lead owns installer changes and integration; reviewers are read-only unless assigned specific files.

## Release checks

Verify fresh installation, repeat installation, updates, preservation of user-owned files, dry runs, replacement backups, path handling, and optional Claude team configuration. Scan the exact staged files and git notes for sensitive content before an authorized public push.
