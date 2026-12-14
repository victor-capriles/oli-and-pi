# Foundational thinking

Sketch one real caller using the proposed interface. Show what it passes, what it gets back, and what it needs to decide. Follow the common read and write paths before choosing a data model.

- Keep each module or interface focused on a coherent responsibility. Expose the operations the caller needs. When implementations share a contract, preserve the behavior callers rely on, including errors and side effects.
- Pass collaborators in explicitly when it clarifies ownership or enables a focused test. Add interchangeable implementations for a current requirement and keep the shared contract as small as the caller's use allows.
- Use one authoritative representation for each fact. Derive a status from its source when storing both would allow them to disagree.
- Give mutable state one clear owner. Make its lifetime and the operations that can change it visible to callers. When several actors write independently, check whether they can own separate state.
- Treat repeated special cases or callers that must know internal rules as evidence that the interface or data shape needs another look. Recheck the sketch against actual usage before adding more exceptions.
