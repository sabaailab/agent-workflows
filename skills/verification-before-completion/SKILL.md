---
name: verification-before-completion
description: Verify the final state of a code or configuration change before claiming it is fixed, complete, or ready to commit.
---

# Verification before completion

Adapted from [Superpowers](https://github.com/obra/superpowers).

## Evidence gate

1. Identify the requested acceptance criteria and the repository's actual checks.
2. Inspect the final diff, including unintended changes, generated artifacts, and relevant failure paths.
3. Run the necessary checks on the final state. Read the output and exit status; identify exactly which check supports each claim.
4. If a change follows a check, rerun affected checks. Evidence from the same task remains valid when the checked state has not changed.
5. Compare results with the acceptance criteria, not just the implementation plan.
6. Report passed checks, failures, and checks not run to the designated Beads/task writer. Only that authorized writer closes the bead/task, and only when its own completion criteria are met.

## Calibrate the claim

- A passing targeted test proves that case, not the whole suite.
- A passing linter does not prove a successful build or correct behavior.
- A regression test needs evidence that it detects the unfixed behavior.
- Configuration needs parsing and relevant client/tool validation.
- UI behavior needs the relevant interaction checks and visual evidence.
- An agent's completion message needs inspection of its actual changes and results.
- Missing credentials, services, CI access, or test fixtures are verification limits. State them; do not silently report success.
- A review-only request ends with findings and limitations, not automatic fixes, commits, or publication.
