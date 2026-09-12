# Writing good tests

Read this reference when writing or changing tests, adding mocks, or adding test helpers. A test should catch a specific break through observable behavior.

## Name the break

Before writing the test body, identify the production change that should make it fail. Decide whether that change would be a bug or an intentional design decision. Useful tests catch a wrong branch, missing side effect, wrong argument, boundary case, or broken contract.

Derive expected values independently. Prefer literal expectations and hand-checked fixtures. An expectation computed by the code under test or its own helpers can repeat the same bug:

```typescript
// The same builder computes both sides, so the assertion verifies little.
const expected = buildSearchQuery({ tag: 'urgent' });
expect(buildSearchQuery({ tag: 'urgent' })).toBe(expected);

// The expected contract was derived independently.
expect(buildSearchQuery({ tag: 'urgent' })).toBe('tag:"urgent"');
```

Avoid tests that only detect intentional changes to constants, exact message wording, or private structure. Test the behavior that depends on the decision. For example, verify that a failing call is retried the specified number of times and then stops, instead of asserting only the value of a retry constant.

Run scripts against controlled inputs and assert their outputs, side effects, or exit codes. Parsing and structural checks can validate an artifact's format, but a test that only matches its source text does not establish its runtime behavior. For agent instructions, exercise a representative task with a consuming agent when behavioral validation is warranted and available. Human prose does not need a unit test.

Test the contract your code makes at a boundary: the route it registers, query it emits, or payload it produces. The framework's documented mechanics are its maintainers' tests to write. If upstream behavior exposed an unexpected assumption, one narrow characterization test can protect that assumption.

The same distinction applies within application code. Constructors, getters, constants, and trivial forwarding need focused tests when they validate, normalize, default, derive, enforce, or cause side effects. Otherwise, test the first consumer-visible result that depends on them.

Before proceeding, check that the test has an observable failure and its expectation does not reuse the implementation's logic.

## Exercise the real component

Assert the real component's behavior. A test that only confirms a mock exists says little about the component:

```typescript
// Observable behavior.
expect(screen.getByRole('navigation')).toBeInTheDocument();

// Only confirms that a mock element was rendered.
expect(screen.getByTestId('sidebar-mock')).toBeInTheDocument();
```

Learn the real method's side effects before replacing it. Mock a slow or external operation at its boundary while keeping the behavior the test needs real. When unsure, run against the real implementation first and observe which dependency needs to be controlled.

```typescript
// This replacement may remove a config write that duplicate detection needs.
vi.mock('ToolCatalog', () => ({
  discoverAndCacheTools: vi.fn().mockResolvedValue(undefined)
}));

// A lower-level replacement can leave the config behavior in place.
vi.mock('MCPServerManager');
```

When arguments, call counts, or ordering are part of the boundary contract, assert them. A fake that accepts anything can conceal the wrong branch. Give success, error, and malformed responses distinct fixtures when the behavior differs.

Mock responses should represent the real documented data structure. A partial response can pass a narrow test while downstream code fails on an omitted field. Keep fixtures concrete and explain deliberate omissions.

Cleanup used only by tests belongs in test utilities unless the production component owns that resource's lifecycle. Do not add a production method solely to make an internal detail convenient to test.

Prefer an integration test with real components when mock setup outgrows the test logic, doubles drift from actual interfaces, or a test fails only because its mock changed. If more than half of the test is mock setup, consider whether an integration test or a narrower boundary would simplify it.

## Ship the evidence with the behavior

Run the smallest meaningful test against the unfixed behavior. Confirm that the intended assertion fails. After implementation, rerun the test and the relevant surrounding checks. An unrelated import, fixture, or environment failure does not establish the regression.

Never discard existing user or teammate work to recreate a test-first sequence. Use an isolated prior-state check when practical and disclose any limit to the red/green evidence.

Before finishing, consider realistic mutations:

- A wrong constant or argument.
- The wrong branch handler.
- A missing state change or side effect.
- An empty or default return.
- Missing validation for zero, empty, unauthorized, or malformed input.

For behavior the change must protect, at least one relevant test should fail under the corresponding mutation. If none would fail, the behavior may be unprotected or the assertion may repeat the implementation.

Watch for shared setup and expected values that guarantee equality, tests that fail on every redesign but miss accidental breakage, assertions on mock-only elements, and tests added solely to raise coverage. Keep the tests that demonstrate the requested behavior and its meaningful failure paths.
