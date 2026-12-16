# Record Template

Use this template in record mode, after implementation. Start from the proposal when one exists: keep its Problem, Goal, and Out of scope sections, and add the sections below. Remove sections that do not apply and add others the feature needs, such as "Performance Impact" or "Security Considerations".

When filling in the template, use actual project file paths and label each code block with the language of its snippet.

````markdown
# [Feature Name]

> **Status: Implemented.** [Links to the proposal, previous versions, and roadmap step.]
> Version: [X.Y] | Last updated: [YYYY-MM-DD] | Contributors: [Names and roles]

## Changes From Proposal

[What changed between the approved proposal and what was built, and why. Write "None" if nothing changed.]

- [Change 1 and reason]
- [Change 2 and reason]

## Problem Statement

[Describe the problem this feature solves]

- [Specific issue 1]
- [Specific issue 2]
- [Specific issue 3]

[Explain the impact if this isn't solved]

## Goal

[What does success look like? List the specific outcomes]

1. [Outcome 1]
2. [Outcome 2]
3. [Outcome 3]

**Out of scope:**

- [Item and reason]

## Approach Overview

[High-level explanation of the solution strategy]

We combine:

1. **[Component/Pattern 1]** - [What it does]
2. **[Component/Pattern 2]** - [What it does]
3. **[Component/Pattern 3]** - [What it does]

[Provide a concrete example or analogy to make it clear]

```text
[Code snippet showing the key pattern]
```

[Explain the benefit of this approach]

## Implementation

### [Component 1 Name]

**Implementation**: [Where this lives in the codebase]

```text
[Key data structures or classes]
```

**Functions:**

- `function_1()` - [What it does]
- `function_2()` - [What it does]

### [Component 2 Name]

**Implementation**: [Enhanced in X endpoint/module]

**Monitoring:**

- [What gets monitored]
- [Actions taken on events]

**Coverage:**

- [Scenario 1]
- [Scenario 2]

### [Component 3 Name]

**Implementation**: [Class/method signature]

```text
[Key implementation code]
```

#### [Issue/Challenge Resolved]

**Issue Resolved**: [Brief description]

**Problem:** [What was broken or difficult]

**Solution:**

```text
[Before and after code comparison]
```

#### [Affected Files/Modules]

- `[first file path]`
- `[second file path]`

#### [Standard Pattern/Convention]

[If you established a repeatable pattern, document it]

```text
[Standard implementation pattern]
```

**Key Design Choices:**

1. [Choice 1 and rationale]
2. [Choice 2 and rationale]

**Benefits of [Pattern/Approach]:**

- [Benefit 1]
- [Benefit 2]

#### [Additional Improvements]

**Improvement**: [What was enhanced]

**Changed:** [Which files]

- **Before:** [Old approach]
- **After:** [New approach]

#### Test Updates

**[Test files/patterns] updated** with [necessary changes]:

```text
[Test update pattern]
```

**Why needed:** [Explain the reasoning]

## Design Decision: [Important Decision]

### Decision

**[What was decided]**

### Rationale

1. **[Reason 1]**: [Explanation]
2. **[Reason 2]**: [Explanation]
3. **[Reason 3]**: [Explanation]

### Alternatives Considered

- [Alternative and why it was rejected]

## Data Flow ([Scenario Name])

### 1. [Step 1 Description]

```text
[Action] -> [Effect]
```

### 2. [Step 2 Description]

```text
[Trigger]
-> [Action 1]
-> [Action 2]
```

### 3. [Step 3 Description]

```text
[Check/condition]
-> [Branch 1]: [Outcome]
-> [Final state]
```

## Code Touch Points

### [first file path]

- [Change 1]
- [Change 2]

### [second file path]

- [Change 1]
- [Change 2]

## Observability

### [Logging/Monitoring Aspect]

[Pattern description]:

```text
[Logging pattern example]
```

**Rationale:** [Why this approach was chosen]

### [Metrics/Tracking]

[Description of what gets tracked]:

```text
[Example log line or metric]
```

## Known Limitations

### [Limitation 1]

[Description of what doesn't work or has constraints]

**Future mitigation:** [How this could be improved]

## Additional Notes

[Any other relevant information, gotchas, or context]
````
