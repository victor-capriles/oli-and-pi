# Boundary discipline

- Trace an input from the CLI, configuration, file, network, or external service to the first business decision it affects. Validate the external representation at the boundary that has enough context to explain a failure.
- Give internal callers a representation that expresses what the boundary established. Keep checks for distinct business rules and validate again at independent trust boundaries when their contracts require it.
- Use a **functional core with a thin imperative shell** where it makes the flow easier to follow. Put business rules in functions that work on ordinary values and can be tested in isolation. Keep network calls, storage, and framework wiring in the coordinating code.
- Verify a valid input reaches the intended operation and an invalid input fails at the expected boundary with enough context to diagnose the problem.
