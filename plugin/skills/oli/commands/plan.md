---
description: "Break an accepted design doc or confirmed intent into vertical, session-sized build tasks. Stops for approval."
argument-hint: "Design doc path (optional)"
---

Run the plan step on the accepted design doc given with this command, or on the intent confirmed in this chat. Do not write code.

1. Load the `task-planning` skill and follow it.
2. If planning shows the work needs a design doc (more than one PR, or a choice between approaches), stop and suggest a proposal with the `design-doc` skill (`/spec`).
3. Stop with the plan for approval. The next step is `/build`.
4. If the developer asks for tracker items after approving the plan, use `issue-tracking` and its subtask reference to preview one item per task and confirm the parent and destination before creating them.
