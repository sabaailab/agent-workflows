---
name: systematic-debugging
description: Investigate a coding bug, failing test, or unexplained runtime behavior by reproducing it and testing a concrete root-cause hypothesis.
---

# Systematic debugging

Adapted from [Superpowers](https://github.com/obra/superpowers). See the package's [source provenance](https://github.com/sabaailab/agent-workflows/blob/main/UPSTREAM.md).

## Find the cause

- Confirm the requested scope: diagnosis alone does not authorize a fix.
- Read the exact failure, relevant code, recent changes, and git history with notes. Reproduce with the smallest meaningful case; distinguish a test assertion from a broken test environment.
- Trace the input or state through the relevant boundaries. Compare a working path with the failing one. Add temporary diagnostics only within the authorized scope.
- Do not print secrets or dump the environment. Check whether a named variable is set without exposing its value; redact diagnostic data.
- State a specific hypothesis and test one causal change at a time. Record what the observation rules out.

## Fix and verify

- When implementation is authorized, add a regression test before the fix where feasible, then make the smallest change addressing the demonstrated cause.
- Use `test-driven-development` for the red/green check and `verification-before-completion` for the final evidence when those skills are installed. Otherwise, verify that the regression detects the unfixed behavior, rerun it after the fix, and run the repository's relevant checks on the final state.
- After repeated unsuccessful hypotheses, stop speculative editing and re-examine the model of the system. Explain any decision requiring the user's input; continue safe evidence gathering when useful.
- If the cause is environmental or external, distinguish confirmed facts from uncertainty. Do not disguise a workaround as a proven root-cause fix.
- Return the cause, rejected hypotheses, verification, and remaining uncertainty to the designated Beads/task writer; update the record yourself only if you own that write role.

For a deep call chain, read [root-cause-tracing.md](root-cause-tracing.md). For timing failures, read [condition-based-waiting.md](condition-based-waiting.md). For additional boundary protection after identifying the cause, read [defense-in-depth.md](defense-in-depth.md).
