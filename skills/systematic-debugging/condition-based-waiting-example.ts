// Standalone examples for a test suite that exposes a synchronous event reader.
// Prefer an equivalent wait utility already provided by the test framework.

export interface ObservedEvent {
  type: string;
  data?: unknown;
}

export interface EventReader<TEvent extends ObservedEvent = ObservedEvent> {
  getEvents(threadId: string): readonly TEvent[];
}

/** Wait for the first event of the requested type. */
export async function waitForEvent<TEvent extends ObservedEvent>(
  eventReader: EventReader<TEvent>,
  threadId: string,
  eventType: string,
  timeoutMs = 5000
): Promise<TEvent> {
  const startTime = performance.now();

  while (true) {
    const event = eventReader.getEvents(threadId).find(item => item.type === eventType);
    if (event) return event;

    if (performance.now() - startTime >= timeoutMs) {
      throw new Error(`Timeout waiting for ${eventType} event after ${timeoutMs}ms`);
    }
    await new Promise(resolve => setTimeout(resolve, 10));
  }
}

/** Wait until at least count matching events exist; return the current matches. */
export async function waitForEventCount<TEvent extends ObservedEvent>(
  eventReader: EventReader<TEvent>,
  threadId: string,
  eventType: string,
  count: number,
  timeoutMs = 5000
): Promise<TEvent[]> {
  const startTime = performance.now();

  while (true) {
    const matchingEvents = eventReader.getEvents(threadId).filter(item => item.type === eventType);
    if (matchingEvents.length >= count) return matchingEvents;

    if (performance.now() - startTime >= timeoutMs) {
      throw new Error(
        `Timeout waiting for ${count} ${eventType} events after ${timeoutMs}ms (got ${matchingEvents.length})`
      );
    }
    await new Promise(resolve => setTimeout(resolve, 10));
  }
}

/** Wait for the first event that satisfies a synchronous predicate. */
export async function waitForEventMatch<TEvent extends ObservedEvent>(
  eventReader: EventReader<TEvent>,
  threadId: string,
  predicate: (event: TEvent) => boolean,
  description: string,
  timeoutMs = 5000
): Promise<TEvent> {
  const startTime = performance.now();

  while (true) {
    const event = eventReader.getEvents(threadId).find(predicate);
    if (event) return event;

    if (performance.now() - startTime >= timeoutMs) {
      throw new Error(`Timeout waiting for ${description} after ${timeoutMs}ms`);
    }
    await new Promise(resolve => setTimeout(resolve, 10));
  }
}

// Example flow in a test:
// await waitForEventCount(reader, threadId, 'TOOL_CALL', 2);
// await abortOperation();
// const results = await waitForEventCount(reader, threadId, 'TOOL_RESULT', 2);
// expect(results).toHaveLength(2);
//
// Pass a finite, nonnegative timeout. A reader or predicate error rejects the
// returned promise, including errors after a poll. These examples require a
// JavaScript runtime with performance.now() and setTimeout().
