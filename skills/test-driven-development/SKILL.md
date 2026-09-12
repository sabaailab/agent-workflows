---
name: test-driven-development
description: Implement or fix software behavior with a meaningful failing test, a minimal change, and a verified red-to-green result.
---

# Test-driven development

Adapted from [Superpowers](https://github.com/obra/superpowers). Follow the repository's test conventions and the user's scope.

- Read [writing-good-tests.md](writing-good-tests.md) before writing or changing tests.
- Describe the behavior and the production change that would make the test fail. Prefer observable behavior over calls to internal helpers or mock expectations.
- Write the smallest meaningful test. Use integration tests for component boundaries and focused unit tests for pure logic as appropriate.
- Run it against the unfixed behavior. Confirm the intended assertion fails, not an unrelated import, fixture, credential, or environment error.
- Implement the smallest complete change and rerun the test. Then run relevant surrounding tests and other required checks.
- Refactor only when it improves the requested change, keeping tests green. Do not weaken a valid assertion to accommodate a broken implementation.
- For a regression, give the red/green evidence to the designated Beads/task writer, or record it yourself if you own that write role.

## Existing work and exceptions

Never delete user or teammate work because it was written before a test. If implementation already exists, establish the regression against the prior behavior in an isolated worktree or equivalent reversible check when practical.

Documentation, generated artifacts, configuration, and disposable experiments may need a different proof, such as a parser, build, tool dry run, or browser check. State the appropriate verification and any limitation. Do not invent a unit test for prose or block a trivial change on a new testing framework.

If a reliable automated reproduction is unavailable, document the strongest feasible check and the gap. Do not claim a verified red/green cycle that was not observed.
