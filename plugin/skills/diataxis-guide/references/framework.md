# Diataxis Framework

## Purpose

Diataxis describes four distinct documentation needs. Classify material by what the reader needs now, not by the product component being discussed or by a conventional page title.

| Type | Reader need | Knowledge orientation | Organising principle |
| --- | --- | --- | --- |
| Tutorial | Build skill and familiarity | Practical learning | A guided lesson and its learning journey |
| How-to guide | Complete a real task | Practical work | The reader's goal or problem |
| Reference | Find dependable facts | Information for work | The product or system being described |
| Explanation | Develop understanding | Conceptual study | A bounded topic, question, or rationale |

These types complement each other. They should be connected, but they are not interchangeable.

## Decide the Type

Ask these questions in order:

1. Is the reader new to this activity and seeking a guided experience that builds capability? Choose a **tutorial**.
2. Does the reader already know the domain and need to achieve a specific outcome? Choose a **how-to guide**.
3. Does the reader need exact details, supported values, constraints, or behaviour? Choose **reference**.
4. Does the reader need context, a rationale, a comparison, or an answer to why? Choose **explanation**.

If more than one answer is true, identify the primary reader need. Move secondary material into linked, purpose-specific documents when it interrupts the main purpose.

## Tutorials

Tutorials are lessons. Their value lies in the learner completing meaningful activities and gaining confidence, not in covering every product option.

### Build a tutorial around

- A stated, achievable result that gives the learner an early picture of the destination.
- A reliable starting point, explicit prerequisites, and a linear path with small concrete actions.
- Visible results and expected observations throughout, including likely signs of failure where they are known.
- Language that guides the learner through a shared sequence: what to do next, what should happen, and what to notice.
- A scenario narrow enough that its instructions can be tested end to end.

### Exclude from a tutorial

- Long conceptual explanations and historical context.
- Several equal alternatives or every configurable option.
- Open-ended tasks that cannot be completed as one learning experience.

Link to a how-to guide for a production task, reference for options and exact details, and explanation for theory or rationale.

## How-to Guides

How-to guides guide an already-capable reader through a particular real-world problem or desired result. They are not miniature courses and should be defined by the reader's objective, not by a feature's controls.

### Build a how-to guide around

- A title and opening that identify the task or problem in the reader's own terms.
- The conditions in which the guidance applies and the knowledge the reader is expected to bring.
- A usable sequence of actions, checks, decisions, and branches that reflects the task's actual complexity.
- An ordering that supports the reader's work and minimises needless context switches.
- Only the details needed to make the task succeed safely and correctly.

### Exclude from a how-to guide

- Step-by-step teaching for a novice audience.
- Broad discussion, history, or implementation rationale.
- An exhaustive inventory of options and capabilities.

Where readers need a choice to complete the task, describe the choice in task terms. Link to reference for all supported options and explanation for trade-offs beyond the immediate decision.

## Reference

Reference is a factual description that readers consult to find reliable, exact information. Its organisation should reflect the product's conceptual structure so that the documentation and system can be navigated together.

### Build reference around

- Accurate, neutral statements of behaviour, inputs, outputs, defaults, limits, warnings, and error conditions.
- Predictable organisation, vocabulary, and presentation across similar entries.
- A structure that follows the relevant API, command, configuration, schema, component, or data model.
- Concise examples where they disambiguate usage without becoming a tutorial.

### Keep out of reference

- Recommendations framed as universal advice.
- A narrative walkthrough designed to reach a user goal.
- Extended reasoning, history, or advocacy.

Generated reference can help preserve accuracy, but it does not replace task guidance, learning material, or conceptual explanation.

## Explanation

Explanation helps readers form a connected understanding. It treats a topic with enough distance to discuss why it exists, how it relates to other ideas, and what implications or alternatives matter.

### Build explanation around

- A bounded question or topic, often prompted by a reader's implicit or explicit "why".
- Background, design constraints, historical context, consequences, examples, and relevant analogies.
- Connections between concepts, including alternatives and reasoned perspectives where useful.
- Clear boundaries that stop the discussion from absorbing every instruction and fact about the product.

### Keep out of explanation

- A procedural path for completing a task.
- A complete parameter, API, or configuration catalogue.
- Unlabelled opinion presented as an unqualified product fact.

Link to how-to guides and reference when readers need to act on or look up the discussed topic.

## Applying Diataxis to a Documentation Set

Use Diataxis as a diagnostic guide. Healthy structure grows from individual pieces serving their readers well; it is not created by building a four-quadrant shell before there is content for it.

Work in a short cycle:

1. Select one page, section, known user problem, or pending change.
2. Ask which reader need it represents and whether its language, sequence, and scope serve that need.
3. Identify the smallest worthwhile improvement: clarify its purpose, remove a distraction, move material, split a page, create a missing companion, or add an appropriate link.
4. Complete and publish or commit that improvement, then repeat with the next evidence-based opportunity.

Useful signs of a mismatch include:

| Symptom | Likely correction |
| --- | --- |
| A beginner path repeatedly branches into alternatives | Keep one reliable tutorial route and link alternatives elsewhere. |
| A task page explains background before each action | Move the background to explanation and retain only action-relevant context. |
| An API page recommends a workflow | Keep neutral facts in reference and provide a linked how-to guide. |
| A conceptual page contains command-by-command directions | Keep the rationale in explanation and link to a task guide. |
| A feature catalogue has no user-goal entry points | Add how-to guides only for evidenced user tasks. |

## Canonical Sources

This reference is an original summary of the Diataxis framework. Consult the canonical materials for deeper or current guidance:

- [Diataxis overview](https://diataxis.fr/)
- [Tutorials](https://diataxis.fr/tutorials/)
- [How-to guides](https://diataxis.fr/how-to-guides/)
- [Reference](https://diataxis.fr/reference/)
- [Explanation](https://diataxis.fr/explanation/)
- [Diataxis as a guide to work](https://diataxis.fr/how-to-use-diataxis/)
