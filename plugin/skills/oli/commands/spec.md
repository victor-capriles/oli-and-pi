---
description: "Turn a request into a confirmed intent and, when the work needs one, a design doc proposal. Stops for approval."
argument-hint: "Work item, GitHub issue or PR, Langfuse trace ID, project document, pasted message, or rough idea"
---

Run the spec step on the request given with this command. Do not plan tasks or write code.

1. Load the `interview-me` skill and follow it. It reads the request and the repository, interviews the developer only when needed, and ends with an intent summary the developer confirms.
2. Load the `design-doc` skill and run its "Does This Need a Design Doc?" check on the confirmed intent.
   - Needed: write the proposal in proposal mode, filled from the intent summary.
   - Not needed: write no doc.
3. Stop and report:
   - whether a doc was written, and which check decided it;
   - the doc path, or the intent summary when there is no doc;
   - open questions;
   - the next step: `/plan` for work with several steps, or solve it directly for small, clear work.
