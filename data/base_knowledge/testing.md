# Software Testing

## Section 1: The Testing Pyramid

The testing pyramid is a model for how a healthy test suite should be shaped: many fast, cheap unit tests at the base, fewer integration tests in the middle, and very few slow, expensive end-to-end tests at the top. The shape matters because unit tests run in milliseconds and pinpoint failures precisely, while end-to-end tests are slow, brittle, and often fail for reasons unrelated to the actual bug (network flakiness, timing issues). A test suite shaped like an inverted pyramid — mostly slow E2E tests — is a common anti-pattern that makes CI pipelines slow and unreliable.

## Section 2: Unit Testing

A unit test verifies a single, small piece of behavior — typically one function or method — in isolation from the rest of the system. "Isolation" is the key word: a true unit test doesn't hit a real database, make a real network call, or depend on the current date/time unless that's explicitly what's being tested. External dependencies are replaced with mocks, stubs, or fakes so the test is fast, deterministic, and only fails when the unit under test actually has a bug — not because an unrelated service was down.

## Section 3: Mocking

Mocking replaces a real dependency with a fake object that mimics its interface but returns pre-programmed responses, allowing tests to run without hitting real external systems like an LLM API or a database. Python's `unittest.mock` (or the `pytest-mock` plugin) provides `Mock` and `MagicMock` objects that record how they were called, letting a test assert things like "the OpenAI client's `chat.completions.create` was called exactly once with this specific prompt." Over-mocking is a real risk, though — a test that mocks so much of the system under test that it no longer exercises real logic gives false confidence.

## Section 4: Mocks vs Stubs vs Fakes

These terms are often used loosely, but they mean different things. A stub returns hardcoded, canned responses regardless of input. A mock additionally records how it was called so a test can assert on that interaction (e.g., "was this called exactly once?"). A fake is a lightweight but genuinely working implementation — a fake in-memory database, for instance, that actually stores and retrieves data, just not durably. Choosing the right one matters: mocks over-specify implementation details and can make tests brittle to refactors, while fakes tend to produce more resilient tests because they test behavior, not call patterns.

## Section 5: Integration Testing

Integration tests verify that multiple components work correctly together — for example, that a `SearchSession` correctly wires together a real `VectorStore`, real embeddings, and a real (or realistically faked) LLM call, producing a sensible end-to-end answer. These tests catch bugs that unit tests miss, such as mismatched interfaces between two components that each pass their own unit tests individually but don't actually fit together correctly. They're slower and more expensive to maintain than unit tests, so they're typically reserved for the most critical interaction paths rather than every possible combination.

## Section 6: Test-Driven Development

Test-Driven Development (TDD) is a workflow where a failing test is written before the implementation code that makes it pass, following a "red, green, refactor" cycle: write a failing test (red), write the minimal code to pass it (green), then clean up the implementation without changing behavior (refactor). Proponents argue TDD forces better API design because you experience your code as a caller before you write it. Critics argue strict TDD can be slow for exploratory work where the right design isn't known upfront — a middle ground many teams adopt is writing tests soon after (rather than strictly before) implementation.

## Section 7: Assertions and Test Clarity

A good test asserts one clear thing and fails with a message that immediately tells you what went wrong, without needing to read the test's internals. Testing frameworks like `pytest` support plain `assert` statements with automatic introspection, showing exactly which values didn't match on failure. Tests that assert many unrelated things in one function, or use vague assertion messages, slow down debugging when they fail — the whole point of a fast test suite is undermined if a failure still requires ten minutes of investigation to understand.

## Section 8: Fixtures and Test Setup

Fixtures provide a consistent, reusable way to set up the state a test needs before it runs — a temporary directory, a database connection, a pre-populated list of sample objects — and clean it up afterward. `pytest` fixtures (`@pytest.fixture`) are particularly powerful because they support dependency injection into test functions by parameter name, and can be scoped to run once per test, once per test file, or once per test session, depending on how expensive the setup is and whether tests can safely share it.

## Section 9: Flaky Tests

A flaky test is one that sometimes passes and sometimes fails without any code changes, usually due to timing assumptions, shared mutable state between tests, reliance on real network calls, or reliance on the current date/time. Flaky tests are corrosive to a team's trust in CI — once a test is known to be flaky, engineers start ignoring red CI runs altogether, which defeats the entire purpose of having tests. The fix is almost always to remove the source of non-determinism: inject a fixed clock instead of calling `datetime.now()` directly, or replace a real network call with a mock.

## Section 10: Code Coverage

Code coverage measures what percentage of lines (or branches) in a codebase are executed by the test suite. It's a useful signal for finding completely untested code, but it's a poor proxy for test *quality* — a test can execute every line of a function without asserting anything meaningful about its behavior, achieving 100% coverage while catching zero bugs. Coverage is best treated as a floor ("nothing important is completely untested") rather than a target to maximize, since chasing a coverage percentage can lead to writing low-value tests just to move the number.
