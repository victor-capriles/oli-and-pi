---
description: "Explain existing code or answer a question about project documentation. Read only."
argument-hint: "A code question, file or symbol, snippet, documentation link, or local path"
---

Answer from the relevant project sources. Keep code and documentation read-only.

1. Choose the sources from the question.
   - To explain existing code, load `code-explanation`. Read the relevant implementation and any callers needed to explain it. Use the connected GitHub plugin for GitHub source that is unavailable locally.
   - To answer from documentation, load `docs-reader`. Read the relevant local documents or use a connected Codex plugin for external sources.
   - If the question spans both, use both skills and identify which claims come from the code and which come from the docs.
2. Locate the file, symbol, page, or excerpt from the request and the current project. If the needed source is still unclear or unavailable, ask for the specific path, link, or excerpt.
3. Answer in the relevant skill's format and cite the file paths or source links that support the explanation. Call out any part the available sources could not establish.
4. Take follow-up questions in the same chat. Offer `/spec` if the developer wants to turn the answer into a change.
