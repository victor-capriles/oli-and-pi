# Diataxis Review Checklists

Use these checklists to identify the few changes with the greatest impact on the reader. A page does not need to satisfy every checklist; it should satisfy the checklist for its intended type.

## General Review

Check that the document:

- Has a discernible reader, immediate need, and primary purpose.
- Uses a title and opening that set accurate expectations.
- Keeps a single dominant Diataxis type rather than switching between teaching, task guidance, factual description, and discussion.
- Is factually current and identifies any unverified behaviour, prerequisites, or examples.
- Links readers to complementary material without duplicating it.
- Uses the project's terminology and documentation conventions.

## Tutorial Checklist

- The learner can identify the starting point, prerequisites, and achievable end result.
- The path forms one coherent, end-to-end learning experience.
- Each action is concrete and has a clear expected observation or result.
- The sequence makes sense for someone developing the skill, not only for an experienced maintainer.
- The tutorial provides evidence of success early enough to build confidence.
- It draws attention to meaningful observations rather than assuming the learner will notice them.
- It limits explanations, options, and exhaustive configuration details to what is needed for progress.
- Commands, examples, and promised results have been tested where possible.

Common findings:

| Finding | Recommended correction |
| --- | --- |
| The reader faces choices before understanding the basic path | Choose a default path and link to alternative approaches. |
| The page explains theory between every instruction | Move or link the theory to an explanation page. |
| Steps give no way to recognise success | Add representative output, UI state, or a verification step. |
| The goal cannot reasonably be completed in one session | Narrow the lesson or divide it into sequenced tutorials. |

## How-to Guide Checklist

- The task title names a concrete reader goal or problem.
- The document assumes and states the competence or setup the reader needs.
- The guidance begins at a useful point in the reader's work, not at an arbitrary product feature.
- Actions and decisions form a logical sequence, including branches only when they matter to the task.
- The sequence supports efficient work instead of requiring avoidable context switching.
- Practical usefulness is prioritised over exhaustive coverage.
- Teaching, theory, and full option catalogues are linked rather than embedded.
- Preconditions, irreversible actions, risks, and completion checks are clear.

Common findings:

| Finding | Recommended correction |
| --- | --- |
| The page is named after a feature, not a user task | Retitle and reframe around the outcome the reader needs. |
| It begins with a beginner setup lesson | State prerequisites and link to a tutorial. |
| It lists every related setting | Retain task-critical settings and link to reference. |
| It gives a rigid procedure for a variable situation | Add task-relevant decision points or bounds for adaptation. |

## Reference Checklist

- The material describes product behaviour, interfaces, values, constraints, and warnings precisely.
- Headings and entry structure are consistent with comparable reference pages.
- Terminology matches the product and its public interfaces.
- The page is organised to mirror the product's conceptual model where that helps lookup.
- Examples clarify a fact or usage without becoming a guided task.
- Facts are neutral; recommendations, opinions, and rationales are separated or linked.
- The page makes defaults, version boundaries, errors, and limitations discoverable when relevant.

Common findings:

| Finding | Recommended correction |
| --- | --- |
| The page tells the reader which approach is best | State supported facts here and move the judgment to explanation or a how-to guide. |
| Similar APIs or options have inconsistent entries | Apply one predictable schema across entries. |
| The reader must infer defaults or error conditions | Add the missing facts in the relevant entry. |
| A long walkthrough hides individual lookup details | Split the walkthrough into a tutorial or how-to guide. |

## Explanation Checklist

- The page asks or answers a bounded conceptual question.
- It explains context, rationale, constraints, relationships, and consequences.
- It connects the topic to related concepts without expanding into an unbounded history of the product.
- Alternatives and perspectives are labelled and weighed where they help understanding.
- Factual claims are distinguished from interpretation or recommendation.
- Step-by-step task instructions and exhaustive technical details are linked rather than absorbed.
- The reader can leave with a clearer mental model, even if the page does not direct an immediate action.

Common findings:

| Finding | Recommended correction |
| --- | --- |
| The page gives commands to follow | Move the procedure to a how-to guide or tutorial. |
| It lists every option and argument | Link to reference and retain only facts needed for the discussion. |
| It states a design choice without its reasons | Add the relevant constraints, history, and trade-offs. |
| It treats a contested choice as an unqualified fact | State the perspective and explain alternatives fairly. |

## Report Format

Use this format for a focused review:

```markdown
## Diataxis Assessment

**Intended type:** [tutorial | how-to guide | reference | explanation]
**Reader need:** [one sentence]
**Assessment:** [aligned | partially aligned | mixed-purpose | unclear]

## Findings

### [Priority] [Short finding]
**Mismatch:** ...
**Reader impact:** ...
**Recommendation:** ...

## Smallest Next Action
[One concrete change that improves the document now.]
```

Only include findings that materially affect the selected reader need. Separate minor editorial feedback from Diataxis concerns.
