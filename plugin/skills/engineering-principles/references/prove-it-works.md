# Prove it works

Choose the check that directly observes the behavior the change claims to affect.

| Change | Evidence |
|---|---|
| Bug fix | Run the same focused reproduction before and after the edit. Confirm the original failure and the corrected result. |
| Refactor | Capture current behavior with an existing test, representative input and output, or replay. Repeat the check after the change. |
| Integration or user flow | Exercise the real entry point at the smallest practical scope and inspect the resulting output or state. |
| Delegated work | Read the actual diff or artifact and inspect the relevant check result before adopting the change. |

Use compilation, formatting, and lint for the properties they check. When direct verification is unavailable, state what evidence you have and what remains uncertain.
