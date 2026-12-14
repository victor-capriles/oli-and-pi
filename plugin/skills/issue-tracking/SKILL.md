---
name: issue-tracking
description: "Read, draft, create, update, and close work items in a project tracker. Use for bugs, stories, and subtasks in a connected tracker such as Trello, Notion, Jira, or GitHub Issues and Projects."
---

# Issue tracking

## Identify the target

- Use the item link, key, or project context to identify the tracker and its destination. If several accounts, boards, databases, or repositories match, ask for the exact target before writing.
- Use the connected Codex plugin for the selected tracker. Inspect the available operations and the project's existing item types, statuses, and required fields. For GitHub work items, use the GitHub plugin. Project board actions depend on the operations available in that session.
- If a read is unavailable, work from a link and any details the developer can provide. If a write is unavailable, prepare the draft or update proposal with its intended destination and report which action remains pending.

## Draft the item

Read the relevant reference and adapt it to the tracker's native fields. Put information in the item body when the tracker has no equivalent field.

| Work item | Reference |
|---|---|
| A defect with a discrepancy between expected and actual behavior | [Bug](./references/bug.md) |
| A user outcome or a change that needs acceptance criteria | [Story](./references/story.md) |
| A focused piece of work under a parent item | [Subtask](./references/subtask.md) |

Search the known destination for an existing item before creating a new one. Use the project's own conventions for labels, assignees, and priority. Ask for missing required decisions and keep unknown facts visible in the draft.

## Apply changes

1. Preview the intended destination and the exact fields to create or change. For an update, include the existing item link and what will change. Obtain explicit approval before applying the preview.
2. Create or update only the approved item and fields. Read the resulting item when possible and report its link and verified state. After an ambiguous failure, look for the result before retrying.
3. Before closing, check the relevant completion evidence, such as a merged PR or passing acceptance check. Show the proposed transition, resolution note, and links. Close related items only when each has completion evidence and the developer approves the set.
