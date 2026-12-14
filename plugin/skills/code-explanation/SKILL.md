---
name: code-explanation
description: Explain existing code or a change through a walkthrough of what it does, how it works, and why. Use for code questions through /ask or when the developer directly asks for an explanation.
---

# Code Explanation

Read the relevant code and any callers or tests needed to explain the behavior. Cite file paths or links and distinguish what the implementation shows from inferred intent.

## Goal

The explanation should leave the reader able to:

1. Read the code out loud
2. Describe what the code does in plain English
3. Explain *why* each decision was made
4. Apply the same pattern in a different context

## Format: Interview-Style Walkthrough

Present the code in annotated block, follow the example below. For each block of code, explain:

### Example

```python
# the following function takes a list of strings named `values`and returns a new list of strings with duplicates removed, while preserving the original order of the first occurrence of each string.
def _dedupe_preserve_order(values: list[str]) -> list[str]:
    # initialize an empty set called `seen` to keep track of the unique strings we've encountered so far, and an empty list called `result` to store the final deduplicated list.
    seen: set[str] = set()
    result: list[str] = []

    # for each string `v`in the list `values`, check
    for v in values:
        # if `v`is not already in `seen`set`
        if v not in seen:
            # if its not in seen, add it to `seen`
            seen.add(v)
            # and also append it to the `result` list, which will maintain the order of first occurrence.
            result.append(v)

    # after processing all strings in `values`, return the `result` list, which now contains only unique strings in the order they first appeared.
    return result
```

Then provide a series of sentences that explain in simple terms

- **What** is this doing?
- **How** is it doing it?
- **Why** is it done this way?
- **What would break** if it were removed or changed?

## Principles

- **Explain syntax** Just like an interviewee would by reading code out loud.
- **Explain decisions** User can't read intent.
- **Name the trade-off.** If an alternative exists (e.g. `set()` vs ordered dedup), say why it was rejected.
- **Anchor to consequences.** "If you removed this, X would break" is more memorable than "this does X".
- **Keep it honest.** If something is a workaround or a compromise, say so. Hide nothing.

## When to Use This Format

- Explaining a non-obvious function to a teammate unfamiliar with the domain
- Documenting a design decision that isn't obvious from the code alone
- Onboarding someone to a specific pattern or constraint (e.g. LLM-seeded + deterministic-corrected architecture)
- Reviewing a PR and wanting to understand the author's intent before commenting

## What to Avoid

- Skipping the *why* — always explain the reasoning behind non-trivial choices
