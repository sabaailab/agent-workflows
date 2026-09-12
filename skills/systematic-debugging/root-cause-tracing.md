# Root cause tracing

When an error appears deep in a call chain, trace the input or state back to its original trigger. Fixing the last function that notices the error may leave the cause intact.

Use this reference when a stack trace crosses several components, invalid data has an unclear origin, or one test leaves state that breaks another.

## Trace from symptom to trigger

1. Capture the exact symptom and the operation that produced it. For example, `git init` created repository state in the source checkout.
2. Find the immediate call and its inputs:

   ```typescript
   await execFileAsync('git', ['init'], { cwd: projectDir });
   ```

3. Follow callers upward: workspace creation, session initialization, project creation, then test setup. Check the actual value at each boundary.
4. Test the hypothesis. An empty `projectDir` may let a wrapper fall back to the process working directory; verify that behavior in the runtime being used.
5. Find where the bad value originates. A fixture accessed before its setup hook might still contain an empty path:

   ```typescript
   const context = setupTest(); // tempDir is populated by beforeEach.
   const project = createProject('example', context.tempDir); // Too early.
   ```

6. When a fix is authorized, write a regression that catches the premature access. Fix fixture initialization or reject access before setup, then verify the intended operation uses the correct directory.

If tracing reaches a boundary you cannot inspect, state that limit and identify the next evidence needed. Do not present a symptom workaround as a demonstrated root-cause fix.

## Add targeted diagnostics

When manual tracing is insufficient, instrument the boundary before the problematic operation. A stack trace and a small set of relevant inputs can expose the caller:

```typescript
const stack = new Error().stack;
console.error('DEBUG workspace initialization', {
  directoryProvided: directory.length > 0,
  stack,
});
```

Use an output channel visible in the test runner. Capture the test name and relevant line numbers. Inspect each diagnostic field before logging it; paths and stack traces may contain personal information. Redact sensitive values before sharing. Do not dump environment variables, request payloads, or credentials.

Remove temporary instrumentation after the hypothesis is resolved unless maintaining it serves an established logging need.

## Find a test that creates unwanted state

The optional [find-polluter.sh](find-polluter.sh) helper runs matching test files one at a time and stops when a specified file or directory appears. It is a sequential probe, not a binary search.

It requires Bash 3.2 or later, standard Unix tools, and a repository whose `npm test -- <file>` command runs one test file. Windows users need a compatible environment such as Git Bash or WSL; a native Windows installation of the skills does not require or provide Bash. For another test runner, adapt the command to the repository's existing setup.

Read the helper before use. Invoke it by its installed path from an isolated test checkout where the target state does not already exist:

```sh
bash "<installed-skill-directory>/find-polluter.sh" "created-state" "src/**/*.test.ts"
```

Exit status `1` identifies a test after which the target appeared. Status `2` means the probe could not establish a clean result, such as a pre-existing target, no matching tests, or a failing test command. Status `0` means the selected commands succeeded without creating that target. Inspect the reported test's output with the normal runner before drawing a broader conclusion.

The helper executes project tests and their side effects. It cannot reproduce every order-dependent or concurrent failure because it runs files separately. For those failures, preserve the failing order or concurrency in a focused reproduction.

After identifying the original cause, use [defense-in-depth.md](defense-in-depth.md) when a distinct boundary needs additional protection. Record the cause, evidence, and remaining uncertainty on the existing task.
