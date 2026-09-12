# Validation at distinct boundaries

After tracing invalid data to its source, check whether another supported path can bypass the fix. Add validation where a boundary owns a separate invariant or side effect. Repeating the same check in every function adds maintenance without necessarily adding protection.

## Choose the boundary that owns the rule

An entry point can reject an empty directory before creating a project:

```typescript
function requireDirectory(workingDirectory: string) {
  if (workingDirectory.trim() === '') {
    throw new Error('workingDirectory cannot be empty');
  }
  // Continue with the operation's existing directory checks.
}
```

Business logic may need a separate rule if it can be called independently. For example, workspace initialization may require a prepared project directory even when the caller did not use the public project-creation API. Establish the supported callers before adding a duplicate check.

A test harness can protect an authorized fixture root before a filesystem operation. Compare canonical paths by directory components, not a raw string prefix: a sibling whose name starts with the same characters is outside the root. Account for symlinks and the current platform's path semantics. Use a specific task-owned temporary directory, not the entire system temporary directory or the user's home. A preflight path check is not a substitute for isolation when concurrent filesystem changes are possible.

Diagnostics help explain a violation but do not enforce an invariant. Log the boundary, the rejected condition, and a useful error. Avoid credentials, private payloads, and broad environment dumps.

## Verify each protection has a purpose

1. Trace where the invalid value originates and where it is consumed.
2. Identify supported entry paths and the invariant each boundary owns.
3. Fix the source and add only the checks needed for demonstrated bypass paths or consequential side effects.
4. Test each distinct path using observable behavior. Verify that a rejected operation does not perform its side effect.
5. Record which paths were verified and any remaining gap.

For an empty directory that triggers an operation in the wrong working directory, useful protections might include a fixture that rejects access before setup and validation immediately before the filesystem side effect. The need for another layer depends on actual callers and failure paths. A passing suite supports the checked cases; it does not make every related failure impossible.
