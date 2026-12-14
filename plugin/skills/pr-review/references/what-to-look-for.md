# What To Look For In A Review

This reference highlights how to evaluate the quality of a change and what to look for when reviewing a pull request.

Pair this file with `review-principles.md`:

- `review-principles.md` answers: what standard should I apply before approving?
- `what-to-look-for.md` answers: what dimensions should I inspect while reviewing?

## Design

- Check whether the change belongs in this codebase, this module, or a shared library.
- Make sure the new behavior fits the surrounding architecture instead of fighting it.
- Ask whether now is the right time to add the functionality, or whether it introduces premature abstraction.

## Functionality

- Confirm that the change does what the author appears to intend.
- Consider both end-user impact and developer impact.
- Think through important edge cases, failure modes, and surprising interactions.
- Be especially careful with user-visible behavior and concurrent or parallel logic.
- If behavior is hard to infer from code alone, ask for stronger validation or a demonstration.

## Code quality and complexity

- Follow a real caller through the changed path. For each wrapper, flag, or fallback that makes it harder to follow, identify the caller or current behavior it serves.
- Look for a simpler structure that preserves the required behavior. Check for an existing helper in the right layer, a pass-through wrapper to inline, or an obsolete branch to remove. A smaller diff still needs a clear owner for decisions and state.
- Trace a new guard, retry, or special case back to the failure that requires it. Check whether it repairs the failing contract or leaves the same failure for other callers.
- Keep each finding grounded in the affected caller, behavior, or maintenance cost. Explain a concrete simplification when one is supported. Reserve blocking findings for material problems and leave preferences as optional feedback.

## Tests

- Expect tests appropriate to the change unless there is a documented reason not to add them.
- Check that tests validate the changed behavior, not just the happy path.
- Ask whether tests would fail if the code were broken.
- Treat test complexity as real maintenance cost, not free complexity.

## Guard The Bar

A change can make checks pass by lowering the bar instead of fixing the code. Scan the diff for these patterns. Each one is **blocking** unless the PR description or an adjacent comment explains why it is needed.

- **Skipped or deleted tests**: new `@pytest.mark.skip`, `skipif`, or `xfail`; removed test functions or files.
- **Weakened assertions**: removed asserts, or exact checks loosened (`assert result` instead of `assert result == expected`, broader `pytest.raises(Exception)`).
- **Silenced tools**: new `# noqa`, `# type: ignore`, `# pragma: no cover`, or `# nosec`.
- **Relaxed configuration**: lower coverage `fail_under`, Ruff rules added to `ignore` or per-file ignores, MyPy strictness reduced, CI steps removed or set to continue on error.
- **Swallowed errors**: `except Exception: pass`, bare `except:`, or catching and only logging where the caller needs the failure.
- **Faked implementations**: `raise NotImplementedError`, `pass`, `...`, or hardcoded return values in code the tests exercise.
- **Changed expectations**: test expected values edited to match new output without the PR explaining why the old expectation was wrong.

## Naming

- Prefer names that communicate purpose clearly.
- Names should be specific enough to remove ambiguity without becoming noisy.

## Comments And Documentation

- Prefer comments that explain why something exists or why a decision was made.
- Be skeptical of comments that merely restate the code.
- Check nearby existing comments and TODOs to see whether the change invalidates them.
- If the change affects how people build, test, configure, use, or release the system, expect docs to be updated too.

## Style And Consistency

- Follow the repository or language style guide where one exists.
- Do not block on personal style preferences that are outside the defined standard.
- Use `Nit:` for small, optional style improvements.
- Avoid mixing broad style-only rewrites with functional changes in the same review unless the context demands it.

## Every Line And Context

- Review every changed human-written line that is in scope.
- Do not rely only on the diff hunk when the full file or surrounding module changes the meaning.
- If you review only part of the change, say exactly what you reviewed.
- If you cannot understand the code well enough to review it, ask for clarification rather than guessing.

## Specialist Concerns

- Recognize when another reviewer is needed for areas such as security, privacy, accessibility, concurrency, internationalization, or domain ownership.
- If you are not the right reviewer for a critical concern, say so explicitly.

## Code Health

- Judge the change in the context of the whole system, not just the local diff.
- Do not accept changes that make the codebase harder to maintain, less tested, or more confusing without a compelling reason.
- Small regressions still count as regressions.

## Positive Feedback

- Call out good decisions, especially when the author handled a tricky concern well.
- Good reviews reinforce strong habits; they should not only catalog problems.
