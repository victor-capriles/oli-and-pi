# Review Checklist

Use this checklist in review mode. Report each finding with the section it applies to and a suggested fix. Classify findings as **blocking** (the doc misleads or cannot be acted on) or **suggestion** (it would be clearer or more complete).

## All Documents

- [ ] The status line exists and matches reality. Compare it with the code: a doc marked Proposed for code that already ships, or Implemented for code that does not exist, is blocking.
- [ ] Links to previous versions, related docs, and the roadmap or issue work.
- [ ] Out of scope is present and specific.
- [ ] Code blocks show key patterns only, not full files.
- [ ] No emojis.

## Proposals

- [ ] The problem says who is affected and why it matters now.
- [ ] Every Done-when item is testable: someone could check it without asking the author.
- [ ] Assumptions are stated, not hidden in the approach.
- [ ] Each unknown has a way to find out and names the decision it affects.
- [ ] The approach matches the affected areas: nothing changed in the approach is missing from the list, and nothing in the list is unexplained.
- [ ] Large proposals with separable parts name them (Part A, Part B) under Build Steps.
- [ ] Filled Build Steps are vertical outcomes, each with Done when and Verify, as defined by the `task-planning` skill.
- [ ] Ask-first items are listed, or "None" is written explicitly.
- [ ] Every open question has an owner.

## Records

- [ ] "Changes From Proposal" is present, or says "None".
- [ ] Implementation sections match the current code: names, files, and signatures exist.
- [ ] Design decisions include the reasons and the alternatives considered.
- [ ] Known limitations name a future mitigation or say none is planned.
- [ ] Unknowns from the proposal are resolved or carried into Known Limitations.
