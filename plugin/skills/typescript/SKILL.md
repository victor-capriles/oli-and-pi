---
name: typescript
description: "Use when writing, refactoring, or reviewing TypeScript code and tests, including TSX. Covers naming, modules, typing, runtime validation, control flow, documentation, and verification using Google's TypeScript Style Guide as a baseline."
---

# TypeScript standards

Use the [Google TypeScript Style Guide](https://google.github.io/styleguide/tsguide.html) as the default in projects without an established rule. Read `AGENTS.md`, the relevant `tsconfig.json`, package scripts, lint and formatter settings, and nearby code. Respect framework entry points, generated files, and existing public contracts. Keep unrelated formatting and migrations outside the change.

Use [Engineering principles](../engineering-principles/SKILL.md) for shared decisions about interfaces, state ownership, boundaries, and unnecessary abstraction.

## 1. Naming

| Kind | Default | Example |
| --- | --- | --- |
| Types, interfaces, classes, and enums | `UpperCamelCase` | `SearchOptions` |
| Functions, methods, variables, and properties | `lowerCamelCase` | `parseSearchOptions` |
| Module-level constants intended to stay immutable | `CONSTANT_CASE` where it signals a genuine constant | `DEFAULT_PAGE_SIZE` |
| Files and namespace import aliases | `snake_case` for files and `lowerCamelCase` for aliases | `cache_store.ts`, `cacheStore` |
| Type parameters | A short name for an obvious relationship, a role name when several parameters interact | `T`, `Input`, `Output` |

Choose names that explain a value's purpose. Treat acronyms as words, as in `parseHttpUrl`. Prefer `SearchOptions` over an interface prefix or suffix, and use the language's visibility and optionality syntax to express those properties.

## 2. File layout, imports, and exports

- Use ES modules to organize code. Keep imports together near the top, after any project-required file header. Follow the project resolver for import paths and prefer paths a reader can trace easily.
- Import a few well-named symbols directly. A namespace import can be clearer when a module provides many related symbols or generic names that need context.
- Prefer named exports in ordinary modules. Keep helpers local and expose types that consumers need to name. Use a default export where an established framework entry point requires it. Preserve existing import contracts during focused edits.
- Use `import type` for dependencies only needed by the type system when it fits the build configuration. Use `export type` for type-only re-exports. Make a required side-effect import explicit.
- Keep mutable bindings inside their owning module. Export a deliberate operation or getter when consumers need access. Use modules and named functions for namespacing.

## 3. Types and public contracts

| Situation | Practice |
| --- | --- |
| Local values | Let the compiler infer obvious types. Annotate when it clarifies a constraint or prevents accidental widening. |
| Exported API | Add the annotations that `isolatedDeclarations` would require even when the flag is off. This includes return types such as `void` for ordinary exported functions and types for public members when their initializers cannot establish the declaration. |
| Object contracts | Prefer an `interface` for a named object shape. Use `type` for a union, tuple, or another type expression. Check owned object literals with an annotation or `satisfies`. |
| Variants | Use a discriminant when each case carries different data. Check exhaustiveness where each case matters, using a `never` check or the project's equivalent. |
| Absence | Match the surrounding API's `null` or `undefined` convention. Put absence on the field, parameter, or return type where it can occur. Use optional fields when absence belongs to the same state. |
| Collections | Use `T[]` or `readonly T[]` for simple element types. Use `Array<T>` or `ReadonlyArray<T>` to keep unions or inline object element types readable. |
| Generic and derived types | Reuse authoritative types and schemas. Prefer a named shape when a derived type is harder to read. Tie generic parameters to input or established types so a caller cannot choose an arbitrary return type. |

Use distinct domain ID types when confusing the IDs can cause real errors. For a state model, make each variant carry only the data its callers can use.

```ts
/** The result of a lookup, with a value available only on success. */
export type LookupResult<T> =
  | {readonly kind: 'pending'}
  | {readonly kind: 'ready'; readonly value: T}
  | {readonly kind: 'failed'; readonly message: string};
```

## 4. Runtime validation and assertions

- Treat unchecked data from JSON, the network, configuration, or storage as `unknown`. Parse it with the project's schema or a focused runtime check. A custom type guard must verify the fields it claims to guarantee.
- Prefer narrowing through the operation that establishes the fact. `as`, `!`, and `satisfies` act only at compile time. Use a runtime check for data received from outside the program.
- When the checker cannot express an established invariant, keep any assertion next to the evidence and explain any non-obvious assumption. Preserve strictness settings and avoid broad suppression or `any` as a workaround.

```ts
/** The export format accepted by the project. */
export interface ExportOptions {
  readonly format: 'csv' | 'json';
}

/** Reads the export format from untrusted input. */
export function parseExportOptions(input: unknown): ExportOptions {
  if (typeof input === 'object' && input !== null && 'format' in input) {
    const format = input.format;
    if (format === 'csv' || format === 'json') {
      return {format};
    }
  }
  throw new Error('Expected the export format to be csv or json');
}
```

## 5. Functions, classes, and state

- Prefer function declarations for named functions and arrow functions for short callbacks. When passing an instance method as a callback, preserve its receiver deliberately. Keep a stable handler reference when it must later be removed.
- Use plain functions and object interfaces when they describe the work. Use a class when it owns behavior or a lifecycle. Choose the narrowest appropriate member visibility and make fields `readonly` when they are initialized once. Match the project's conventions for runtime-private fields.
- Prefer straightforward parameters. A named options object helps when several parameters share a type or need names for clarity. Keep default parameter expressions free of side effects.

## 6. Statements, expressions, and formatting

- Use `const` for bindings that stay fixed and `let` for reassignment. Declare one binding per statement. Prefer array and object literals for ordinary collections.
- Brace control-flow bodies, including single statements. Prefer `for...of` when iterating values. Use the project's exhaustive switch pattern and make case termination explicit.
- Use `===` and `!==` by default. When the contract accepts both forms of absence, an intentional comparison with `null` can cover both. Check presence explicitly when `0`, `false`, or an empty string is valid.
- Follow the repository's formatter. Google's defaults include single quotes for ordinary strings and explicit statement terminators. Use template literals where interpolation improves clarity.

## 7. Errors and async work

- Throw an `Error` or an appropriate subclass. Keep `try` blocks focused on the operation you intend to handle. Narrow caught values before reading their properties.
- Handle failures where the code can recover or add useful context. When wrapping an error, preserve its cause through the project's error convention.
- Follow the project's async conventions. For code that starts a promise, make its owner and rejection behavior clear. Use the project's logging facility where it adds diagnostic context.

## 8. Documentation

- Use JSDoc for top-level exported symbols and for other APIs whose contracts need explanation. Document constraints, units, side effects, and meaningful failures. Rely on TypeScript declarations for type information.
- Use line comments for implementation decisions that are hard to infer from the code. Put JSDoc above decorators. Mark deprecated APIs with `@deprecated` and give callers a concrete migration path.

## 9. Final checks

1. Confirm naming, imports, and formatting follow the project's tools and local conventions.
2. Verify where external input is checked, how absence is modeled, and which states a caller can handle.
3. Check that the exported API exposes the intended types and keeps its existing consumers working.
4. Run the project's type check, lint or formatter checks, and relevant behavior tests. For a boundary change, exercise an accepted input and the expected handling of invalid input.
