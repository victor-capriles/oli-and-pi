---
name: tdd
description: "Use a failing-before, passing-after check for a bug fix with a focused test or executable reproduction, or when the developer requests test-driven work."
---

# Focused TDD

Use the smallest check that can distinguish the broken behavior from the intended behavior. Match the repository's test conventions and use an existing test path when practical.

1. Identify the affected entry point, current behavior, and expected outcome. Choose a focused test that exercises that behavior with an input that triggers the bug.
2. Add or run the check before editing the production path. Confirm it fails for the expected reason. A passing check or an unrelated setup failure needs a better reproduction before it can serve as evidence.
3. Trace the failure to its cause and make the smallest complete fix. Preserve existing assertions and nearby behavior the change is meant to keep.
4. Run the same check again with the same input and expected outcome. Run relevant neighboring checks when the change affects a wider contract. Report the failing-before and passing-after results.

When a new automated regression test would require disproportionate setup or brittle fixtures, use a focused script, a documented manual reproduction, or another repeatable check. If the failure cannot be observed in the available environment, report what blocked it and what you could verify. Label the missing before-and-after evidence clearly.
