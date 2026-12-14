# Make operations idempotent

Identify the logical operation and the durable state that shows whether it already succeeded. Reuse the same identity across retries.

Check three situations:

1. A successful operation runs a second time and reaches the same intended state.
2. Check each point where work becomes durable. Consider an interruption immediately before and after each database commit, saved checkpoint, or external write, including the gap between a successful write and recording its outcome locally. On retry, reconcile the durable state and complete only the missing work.
3. Two attempts overlap. If duplicate writes matter, use the system's existing atomic constraint, idempotency key, or single owner.

Verify replay and recovery at those points with the project's available tests or a controlled reproduction. Say which cases you could exercise. For example, when a pull request creation response is lost, look for the pull request for the same head and base before sending another create request.
