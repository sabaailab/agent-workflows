# Condition-based waiting

Wait for the state an asynchronous test needs. A fixed delay guesses when that state will exist, which can fail under load or waste time on a fast machine.

Use this pattern for events, state changes, counts, or files that appear asynchronously. When timing itself is the behavior under test, such as debouncing, use the repository's clock controls or a justified timing assertion.

## Wait for an observable condition

```typescript
// A delay does not establish that the result exists.
await new Promise(resolve => setTimeout(resolve, 50));
expect(getResult()).toBeDefined();

// A condition establishes the state the assertion needs.
await waitFor(() => getResult() !== undefined, 'result to become available');
expect(getResult()).toBeDefined();
```

Prefer the test framework's existing wait utility. When a small synchronous predicate is appropriate, this example shows a bounded poll:

```typescript
async function waitFor(
  condition: () => boolean,
  description: string,
  timeoutMs = 5000
): Promise<void> {
  const startTime = performance.now();

  while (!condition()) {
    if (performance.now() - startTime >= timeoutMs) {
      throw new Error(`Timeout waiting for ${description} after ${timeoutMs}ms`);
    }
    await new Promise(resolve => setTimeout(resolve, 10));
  }
}
```

Read the current state inside the predicate on every check. Choose a polling interval that fits the system; a busy loop or unnecessarily short interval wastes CPU. Use a finite timeout with a useful failure message. If the predicate reads asynchronous state, use the framework's supported async wait rather than passing an unresolved promise to this synchronous example.

Examples of useful predicates include:

- An event exists: `events.some(event => event.type === 'DONE')`.
- A component reached its ready state: `machine.state === 'ready'`.
- The expected count arrived: `items.length >= 5`.
- A file appeared: `existsSync(outputPath)`.
- Several required states hold: `result.ready && result.value > 10`.

[condition-based-waiting-example.ts](condition-based-waiting-example.ts) provides standalone TypeScript examples for waiting on an event, an event count, or a matching event. Its small event-reader interface replaces project-specific imports. Adapt it to an existing test setup; it is not an installed runtime dependency.

## When a delay measures real behavior

A timer test may need elapsed time after an observable trigger. For a component that emits output every 100 milliseconds, first establish that it started, then advance a controlled clock by two intervals or wait the documented duration using the repository's timing conventions.

The test should identify the trigger, the interval being tested, and why the duration is sufficient. A condition wait establishes readiness; it does not prove there are no races elsewhere in the flow.
