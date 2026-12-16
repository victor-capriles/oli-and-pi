---
name: typescript
description: "Use for writing, refactoring, or reviewing TypeScript code and tests, including TSX. Covers portable guidance for typing, imports, logging, testing, documentation, and formatting. Read the current repository's own conventions for project-specific architecture."
---

# TypeScript Standards

## Goal

Keep TypeScript code consistent, safe, and understandable — for humans and AI agents alike.

Standardize new code. Normalize existing code only if the user explicitly agrees cleanup is in scope.
Do the task at hand first. If you notice adjacent improvements, explain the scope and get approval before refactoring them.
Never do large style-only rewrites in files you are not already modifying.

## Repository-specific guidance

Read `AGENTS.md`, relevant architecture notes and nearby code, `tsconfig.json`, package scripts, and lint and formatter settings. Follow the repository's runtime, framework entry points, generated-file conventions, and public contracts. Verify the repository before applying architecture guidance specific to it.

## 1. Shared engineering guidance

Use [Engineering principles](../engineering-principles/SKILL.md), identify the caller's contract, who owns the state, and where untrusted data becomes a typed value. Keep reusable decisions separate from side effects when that makes the code easier to follow or test.

## 2. Naming conventions

| Kind | Convention | Example |
| --- | --- | --- |
| Module or file | Default to `snake_case` and keep runtime or framework naming conventions. | `storage_client.ts` |
| Types, interfaces, classes, and enums | Use `UpperCamelCase` and name the role directly. | `SearchOptions`, `ProcessingState` |
| Error class | Use `UpperCamelCase` with an `Error` suffix. | `InvalidInputError` |
| Functions and methods | Use verb-first `lowerCamelCase` for operations. | `buildContext`, `validateManifest` |
| Variables and properties | Use `lowerCamelCase`. Treat acronyms as words and use established domain abbreviations. | `userDetails`, `parseHttpUrl` |
| Constants | Use `CONSTANT_CASE` for module-level values intended to stay immutable. | `MAX_RETRIES` |
| Booleans | Use an affirmative name that reads naturally in a condition. | `isRetryable`, `hasContext`, `canEdit`, `shouldRefresh` |
| Dates, times, and durations | Use `At` for a moment, `Date` for a calendar date, `Time` for a clock time, and explicit units for numeric values. | `createdAt`, `billingDate`, `localTime`, `retryDelayMs` |
| Caught value | Use `error` or a more specific name when scope needs it. Narrow the value before reading its fields. | `catch (error: unknown)` |
| Tests | Name the scenario and expected behavior in the project's test runner. | `returns an empty result when the query has no matches` |
| Private or unused | Use module scope or member visibility for internal names. Reserve an underscore prefix for intentionally unused required bindings where the project uses it. | `private index`, `_event` |
| Factories | Use `create` for a new instance and `get` for retrieving an existing one. | `createStorageClient`, `getStorageClient` |
| Namespace import aliases | Use `lowerCamelCase` for namespace imports and preserve the style of renamed named imports. | `cacheStore`, `SearchRequest as IndexSearchRequest` |
| Type parameters | Use a short name for an obvious relationship and role names where several parameters interact. | `T`, `Input`, `Output` |

Name an interface for its purpose, such as `SearchOptions`, and express visibility and optionality with TypeScript syntax.

## 3. Typing

All new code should use modern typing consistently.

| Rule | Convention | Example |
| --- | --- | --- |
| Strict checking | Preserve the project's strict settings. Give functions typed inputs and let the compiler infer obvious local types. | `const total = items.length` |
| Exported API | Add the annotations that `isolatedDeclarations` requires even when the flag is off. Check ordinary function returns, including `void`, non-private members of exported classes, and types referenced by the declaration. | `export function reset(): void` |
| Return contracts | Use a concrete return type that matches caller needs. Annotate complex internal returns when it clarifies the contract. | `Promise<SearchResult>` |
| Named object shape | Prefer an `interface`. Use `type` for a union, tuple, or other type expression. Check owned literals with an annotation or `satisfies`. | `const defaults = {limit: 10} satisfies SearchOptions` |
| Nullable and optional | Put `null`, `undefined`, or `?` where absence can occur. Use a union at the point of use when absence differs between callers. | `expiresAt: Date \| null`, `label?: string` |
| Closed choices and variants | Use literal unions for closed choices and a discriminant for variants that carry different fields. Check exhaustiveness where each case matters. | `type Mode = 'read' \| 'write'`, `const unhandled: never = result` |
| Read-only inputs | Accept the narrowest input contract the function uses. Use built-in structural collection types. | `readonly string[]`, `ReadonlyMap<string, Item>`, `Iterable<Item>` |
| Collections | Use `T[]` or `readonly T[]` for simple element types and `Array<T>` or `ReadonlyArray<T>` when a complex element reads more easily inside angle brackets. | `readonly Item[]`, `ReadonlyArray<Success \| Failure>` |
| Generic and derived types | Reuse authoritative types and schemas. Tie generic parameters to input or established types. Name a complicated derived type when it clarifies the contract. | `function first<T>(items: readonly T[]): T \| undefined` |
| `unknown` and `any` | Receive unchecked values as `unknown` and narrow before reading fields. Confine unavoidable `any` to the interop that requires it and explain why. | `const payload: unknown = JSON.parse(text)` |
| Type-only dependencies | Use `import type` and `export type` for symbols used only as types, in the normal import and export groups. Keep runtime imports for constructors, `instanceof`, and metadata consumers. | `import type {Storage} from './storage.ts'` |
| Circular imports | Put shared contracts in a module that owns them. Use a type-only import where the dependency is purely static. | A service and its adapter both import `Storage` as a type. |

Use distinct domain ID types when mixing identifiers could cause a real error. Give each state variant only the data its callers can use.

## 4. Truthiness and absence checks

| Rule | Convention | Example |
| --- | --- | --- |
| Known boolean | Use a boolean directly. | `if (hasContext) { … }` |
| Collections and strings | Check the relevant size. Arrays and objects are truthy even when empty. | `items.length === 0`, `pending.size === 0`, `query === ''` |
| Nullish values | Use strict equality by default. An intentional `value == null` covers both `null` and `undefined` when the contract treats them alike. | `count === undefined`, `deletedAt === null` |
| Missing versus empty | Preserve distinct states. Use `??` to default only nullish values when the contract permits a default. | `retryCount ?? DEFAULT_RETRY_COUNT` preserves `0`. |
| Meaningful falsy values | Check explicitly when `0`, `false`, or `''` is valid. | `retryCount === 0`, `enabled === false` |
| Omitted versus present | Check ownership when an absent key and a present `undefined` differ. With `exactOptionalPropertyTypes`, `field?: T` allows omission and requires `T` when present. | `Object.hasOwn(patch, 'label')` where supported |

Only use optional chaining when the caller can continue with an absent result.

## 5. Expression simplicity

| Rule | Convention | Example |
| --- | --- | --- |
| Bindings and literals | Use `const` for fixed bindings, `let` for reassignment, one binding per declaration, and literals for ordinary arrays and objects. | `const labels = ['open', 'closed'];` |
| Collection expressions | Use `map`, `filter`, `find`, or `some` for one obvious operation. Use a loop when it makes multi-step work, accumulation, or early exits easier to see. | `items.filter((item) => item.isActive)` |
| Arrows | Use concise bodies when the callback's return value is used. Use a block body for side effects and a named helper for reusable decisions. | `items.map((item) => item.id)` |
| Conditional expressions | Keep ternaries short and use statements for multi-step decisions. | `const status = isReady ? 'ready' : 'pending';` |
| Templates | Use template literals where interpolation improves clarity. | `` `Found ${count} items` `` |
| Statements | Brace control-flow bodies, including single statements. Make switch case termination and any intentional fallthrough explicit. | `if (isDone) { return; }` |
| Generators | Use a generator for useful lazy traversal. Document the yielded values, order, and any resource lifetime. | `Generator<Row>` with a JSDoc description of each row. |

## 6. Nested helpers, scope, and decorators

| Rule | Convention | Example |
| --- | --- | --- |
| Named functions | Use declarations for ordinary named functions. Use an arrow when a callback, contextual function type, or lexical `this` calls for it. | `function normalizeEmail(email: string): string` |
| Nested helpers | Keep a function or class local when it genuinely uses local state or its scope is useful. Move reusable decisions to module scope. | A visitor that uses a validated request limit. |
| Lexical state | Pass data in and return it when that makes flow clearer. Avoid surprising rebinding or mutation in an outer scope. | Return accumulated rows from the helper that owns them. |
| Callback arguments | Forward only the intended arguments when adapting an existing function. | `items.map((item) => formatItem(item))` |
| Callback receiver | Wrap a method with an arrow or use the project's binding convention. Reuse the same handler reference for registration and removal. | `const handle = (event: Event) => controller.onEvent(event)` |
| Decorators | Use the repository's decorator mode for clear cross-cutting behavior. Document that a function is a decorator and explain its effect and where it applies. Test the behavior it adds. | A timing decorator that records completion once per call. |
| Static and module helpers | Use a static method for a named construction or lifecycle operation tied to the class. Put standalone behavior in a module-level function. | `Session.fromConfig(config)`, `normalizeEmail(email)` |

The compiler can accept callbacks that ignore arguments. Check the actual callback signature and receiver when passing an existing function to another API.

## 7. Iteration and membership idioms

| Rule | Convention | Example |
| --- | --- | --- |
| Default iteration | Use `for...of` on an iterable for its values. | `for (const item of items)` |
| Keys, values, and pairs | Use a `Map` iterator for pairs or `.keys()` and `.values()` for one part. Use `Object.keys`, `Object.values`, or `Object.entries` for own enumerable string-keyed properties. | `for (const [id, row] of rows)` |
| Object inheritance | If a dict-style object needs `for...in`, guard own properties. Iterate arrays with `for...of` or `.entries()` for values. | `if (!Object.hasOwn(record, key)) { continue; }` |
| Membership | Use the collection's membership operation. Check own property presence where inherited members are irrelevant. | `ids.has(id)`, `roles.includes(role)`, `Object.hasOwn(patch, key)` |
| Indexed iteration | Use `.entries()` for position and value. Use an indexed loop when index arithmetic belongs to the task. | `for (const [index, item] of items.entries())` |
| Parallel iteration | Prefer collecting related values into pairs at the source. When combining separate collections, use the project's zip helper or validate alignment before iterating. | `for (const [name, value] of pairs)` |
| Streaming | Iterate the source incrementally. | `for await (const line of lines)` |
| Mutation | Build a new collection or iterate over a snapshot when edits would change positions or which items the loop visits. | `for (const key of [...cache.keys()])` |

## 8. Suppression policy

| Rule | Convention | Example |
| --- | --- | --- |
| Fix first | Refine the contract, narrow the value, or add a typed adapter at the integration boundary. Keep an assertion beside the check or invariant that justifies it. | Normalize an SDK value into the project's response type at the integration boundary. |
| Compiler baseline | Keep source files checked. Google generally avoids `@ts-expect-error`, with narrow allowance in unit tests. Prefer a checked `unknown` input for runtime validation tests. | A malformed input fixture passed to a parser that accepts `unknown`. |
| Narrow exceptions | Use `@ts-expect-error` on one line only where a type-focused test or explicit project policy calls for it. State the reason. It covers the following line's diagnostics and produces an unused-directive error if there are none. | `// @ts-expect-error -- A type test rejects a numeric query.` |
| ESLint suppression | Disable the specific rule on the affected line and give a reason. | `// eslint-disable-next-line no-console -- This CLI command writes a report to stdout.` |
| File-wide or systematic limitations | Put an approved exception in tool configuration and scope it to the relevant rule and generated or structurally unsupported paths. Preserve strict checks elsewhere. | An ESLint `files` override for a generated directory. |

Use the smallest justified scope. `@ts-expect-error` cannot select one diagnostic code. Avoid `@ts-ignore` and `@ts-nocheck` in new code.

## 9. Function design

| Rule | Convention |
| --- | --- |
| Length | Target 40–50 lines or fewer, including orchestration helpers. For a longer body, explain why the steps belong together or split it along responsibility boundaries. Keep each helper independently testable through its behavior. |
| Parameters | Use up to five parameters. Respect established interface or framework signatures and account for conventional `context` or `logger` arguments separately when the project does. Group cohesive values in a named options object. |
| Nesting | Aim for three levels and use at most four absent a real constraint. Flatten with guard clauses, `continue`, or a helper that owns a distinct decision. |
| Guards | Check preconditions early where the function has enough context to act. Return, throw, or skip the item to keep the main path visible. |
| Defaults | Use cheap, side-effect-free parameter defaults. A new array or object literal in a TypeScript default expression is evaluated for each call that uses it. Keep mutable shared values out of defaults. |
| Input ownership | Treat caller-owned inputs as read-only and copy what you change. Make a deliberate in-place mutation part of the API contract when that is the required operation. A retry should be able to reuse its original input. |
| Local updates | Prefer new values for transformations. Use local mutation when it keeps an accumulator clear and its ownership is confined. |
| Orchestration | Let the main function read in execution order. Name validation, preparation, dependency work, and result construction when each is a real step. Use a plain function for a value transformation. |

```ts
/** Summarizes an attempt history for display. */
export function summarizeAttempts(attempts: readonly number[]): string {
  const latestAttempt = attempts.at(-1);
  if (latestAttempt === undefined) {
    return 'No attempts recorded';
  }
  return `Last recorded attempt was ${latestAttempt}`;
}
```

## 10. Error handling

| Rule | Convention | Example |
| --- | --- | --- |
| Throw specific errors | Throw an `Error` or an appropriate subclass. Name domain exceptions with `Error` and place them where the repository keeps the owning contract. | `new RangeError('Limit must be positive')` |
| Narrow catches | Treat the caught value as `unknown`. Check for the failure you can handle using `instanceof` or a focused predicate for an integration's error contract. | `error instanceof SyntaxError` at a JSON parse boundary. |
| Minimal `try` | Wrap the operation you intend to handle. Keep unrelated business logic outside the catch's scope. | Parse inside `try`, then validate the parsed value separately. |
| Rethrow and wrap | Use `throw error` to propagate the same caught value. When adding context, wrap once in the layer that knows what failed and keep the original as `cause` or the repository's equivalent. | `new Error('Inventory response could not be decoded', {cause: error})` where supported. |
| Broad recovery | Recover only from failures the boundary knows how to handle. Explain a broad catch when it deliberately isolates optional telemetry or another explicitly non-critical operation. Propagate unexpected failures. | A telemetry adapter can report its own delivery failure without changing the operation's result. |
| Runtime validation | Use a parser, runtime check, or repository validation error for external data. An assertion in a test checks a different contract from a type assertion in application code. | An invalid request becomes a typed error result. |
| Cleanup | Release resources in `finally` or use the project's disposer or supported `using` / `await using` pattern. Preserve the original failure when cleanup fails as well. | Close a stream or release a lock after success or failure. |

## 11. Logging

Use the repository logger in application code. Keep the logger's component name stable and pass per-operation context as fields. Use its structured or lazy API where supported and gate expensive diagnostics by level. A CLI can use its designated output stream for a command result.

| Level | Use | Example event |
| --- | --- | --- |
| Debug | Internal flow, decisions, or counts helpful during diagnosis. | `Search candidates filtered` with `candidateCount`. |
| Info | A significant operation or business milestone. | `Search completed` with `requestId` and `resultCount`. |
| Warn | An unexpected condition the application handled. | `Primary catalog timed out; served cached results`. |
| Error | An operation failed and needs diagnosis. | `Search failed` with an approved request ID and sanitized error details. |
| Fatal or critical | The system cannot safely continue or is seriously impaired. | `Catalog could not initialize after retries`. |

| Rule | Convention |
| --- | --- |
| Exception context | Pass the exception through the repository's error serializer when the type, cause, or stack helps diagnosis. For a handled fallback, include a stack only when it adds value. Keep the log at the layer that handles or reports the error. |
| Boundary events | Log start, finish, or failure of significant operations where that helps trace them. Prefer outcomes and decisions such as a fallback or result count. |
| Volume | Summarize after a loop and reserve per-item diagnostics for a justified, scoped trace. |
| Domain context | Include approved identifiers and the relevant integration or operation name. Pass IDs as fields on a stable component logger. |
| Sensitive data | Omit passwords, tokens, secrets, PII, and raw payloads at every level. Use allowlisted fields. Apply the repository's approved redaction before including permitted payload-derived fields or error details. Keep detailed, sanitized diagnostic summaries at debug level. |

## 12. Documentation

Document each module, class, function, method, accessor, and test added or materially changed thoroughly and properly. Use a useful one-liner when that covers the contract. A descriptive test name can supply the one-line test documentation. The repository's conventions determine how documentation is rendered. AI agents are first-class consumers.

Google distinguishes JSDoc for callers from `//` comments about implementation.

| Item | What to document |
| --- | --- |
| Modules | Place `@fileoverview` or the project's file-level equivalent before imports, after any required header. Give simple modules a short purpose statement. Use the guidance below for substantive modules. |
| Top-level exports | Put JSDoc on exported functions, types, constants, and classes. Give the reader a contract, unit, constraint, purpose, or other fact that is absent from the declaration. |
| Classes | Explain what an instance represents, when to create it, what it owns, and any lifecycle requirements. Document contract-bearing fields and constructor arguments. |
| Functions and methods | State the behavior so a caller can use the function from its declaration and comment. Cover inputs, result, relevant failures, side effects, and lifecycle when they matter. Document internal helpers with the same expectation and keep simple ones to a useful line. |
| Overrides | Carry forward the base contract through the project's inherited-documentation convention when it applies and document any added constraints, side effects, or guarantees. |
| Getters, setters, and properties | Describe the value like an attribute, including units or derivation that callers need. Explain validation on assignment if a setter has it. |
| Tests | Explain the scenario and expected behavior. Use a comment for a non-obvious reproduction, fixture, or constraint. |
| JSDoc tags | Put each meaningful tag on its own line. Use `@param` for input semantics, `@returns` for the result, `@throws` for actionable failure conditions, and `@deprecated` with a concrete replacement or migration path. Leave type information to TypeScript. Document what generators yield and when they release resources. |
| Placement and prose | Put JSDoc directly before the declaration and above decorators. Use `/** … */` for a short one-liner and a multi-line JSDoc block when it wraps. Write full sentences with normal capitalization and punctuation. |
| Implementation comments | Use `//` at the surrounding indentation for a constraint, trade-off, invariant, or reason. Use successive line comments for a multi-line explanation. Keep end-of-line comments for short, local clarifications. |
| TODO | Follow the repository format. A useful default is `// TODO(owner): description` with a work item when available. |

### Substantive module overviews

Start with a short summary of the module's responsibility. Cover the following in normal paragraphs, with a reference-style layout only when the module needs one.

1. State what the module produces or controls in concrete terms.
2. Explain why it exists and what problem or drift it prevents.
3. Describe how it works, naming the entry point and the important upstream inputs.
4. State assumptions callers or maintainers must preserve.
5. Describe the limits of the module's decisions and the boundaries it hands off to.
6. Name the caller and when the entry point runs in the request or job lifecycle.

For comment quality, prefer a reason such as `// Keep catalog calls parallel so both results reach the same response.` A comment such as `// Call both catalog functions.` repeats what readers can see in the code.

```ts
/**
 * Builds a stable key for a user's regional cache entry.
 * @param userId The stable user identifier supplied by the account service.
 * @param region The deployment region code, which excludes colons.
 * @returns The key shared by the reader and invalidation worker.
 */
export function buildCacheKey(userId: string, region: string): string {
  return `${region}:${userId}`;
}
```

## 13. Code formatting

| Rule | Convention |
| --- | --- |
| Project formatter | Use the repository's settings for indentation, wrapping, whitespace, and trailing commas. Keep unrelated formatting out of the diff. |
| Fallback layout | Use spaces, two-space block indentation, and comfortably short lines. Place one statement per line and put blank lines between independent top-level declarations or method bodies. |
| Delimiters | Use single quotes for ordinary strings and explicit statement terminators in the Google baseline. Follow the formatter for multiline trailing commas and spacing. |
| Grouping | Use parentheses when they clarify precedence or make a wrapped expression readable. Avoid manual column alignment. |
| Executable scripts | Add a shebang to directly executable scripts that need one for the supported runtime. |

## 14. File layout, imports, and exports

| Rule | Convention | Example |
| --- | --- | --- |
| Layout | Start with the required header and file overview, then imports, constants, types, and declarations grouped by responsibility. | A storage module groups its data contract and its adapter together. |
| Import groups | Follow the repository's ordering or import sorter. Where no order is set, group runtime built-ins, external packages, and local modules with blank lines and sort within each group. | A runtime module import, a library import, then a nearby model. |
| Paths | Prefer readable relative paths within a logical project. Use package entry points or configured aliases where the repository uses them. Respect the runtime's extension rules and keep deep parent paths readable. | `./schema.ts`, `../models`, `@app/storage` as allowed by the resolver. |
| Import style | Import a few well-named symbols directly. Use a namespace when several related or generic names read better with their source. Keep a required side-effect import visible. | `import {parseReport} from './report.ts'`, `import * as fs from 'node:fs/promises'` |
| Type-only imports | Keep `import type` and `export type` with the module's other dependencies and exports. Keep value imports when the program uses them at runtime. | `export type {Report} from './report.ts'` |
| Public surface | Use ES modules to group code. Prefer named exports in ordinary modules and a default export where an established entry point calls for it. Keep internal helpers local and expose types consumers need to name. Preserve existing import contracts during focused edits. | `export function createClient(…): Client` |
| Constants | Put genuine shared constants near their owner and give domain values a name when the meaning matters. | `MAX_SEARCH_LIMIT` |
| Module size | Treat about 400 lines as a soft review threshold. Split by responsibility and callers when a boundary improves the code. | Keep one major service or adapter per file as a default and group related schemas when that makes their contract easier to follow. |

Use the repository's developer workflow to run checks or set up tools.

## 15. Entry points and import-time side effects

| Rule | Convention | Example |
| --- | --- | --- |
| Executable logic | Put startup in a designated application, CLI, worker, or framework entry point. Use a small `main` for script coordination and a runtime-appropriate entry guard only when the same module must be directly executable and safe to import. | A CLI entry module calls `main`, which delegates to an imported command. |
| Import safety | Keep reusable modules safe for tests, tools, and callers to import. Restrict top-level work to imports, definitions, constants, and cheap, side-effect-free setup. | Creating a typed options default is fine. Starting a network request waits for the entry point. |
| Setup | Parse arguments, read deployment configuration, wire dependencies, and arrange shutdown in startup code. Defer connections, subscriptions, timers, cache warmup, and expensive initialization. | Call `startServer(config)` from the runtime entry point. |
| Deliberate side effects | Keep required registration or polyfill imports explicit and near their owner. | An entry point imports a project-required polyfill before using its API. |

## 16. Properties and accessors

| Rule | Convention | Example |
| --- | --- | --- |
| Cheap local views | Use a getter for pure, cheap derived data based on already available state. | `get remainingAttempts(): number` |
| Stored data | Use a field for stored state and `readonly` when the binding belongs to construction. Make a field directly accessible when its visibility and mutability express the contract. | `readonly maxAttempts: number` |
| Explicit work | Use a method for network calls, database access, initialization, cache invalidation, and other observable work. | `await store.loadReport(id)`, `cache.reconfigure(options)` |
| Setters and extension | Keep any setter local and predictable. Use methods for behavior subclasses may need to extend or that deserves an explicit action at the call site. | `updateRetryPolicy(policy)` exposes a change that resets state. |
| Accessor mechanisms | Prefer ordinary getters and setters over custom property descriptors or proxies for routine behavior. Document accessors like attributes. | `/** The current retry delay in milliseconds. */` |

## 17. Shared state and services

| Rule | Convention |
| --- | --- |
| Default state flow | Pass state and dependencies through a parameter, constructor, request context, or the framework's injection mechanism. Keep visibility narrow and follow the project's runtime-private field convention. |
| Constants and state | Use module constants for stable values. Give writable caches, registries, and clients explicit owners with narrow operations. `const` fixes a binding and `readonly` constrains writes through the type. Specify runtime immutability when it belongs to the contract. |
| Lifecycle | Document shared state ownership, make startup idempotent when callers can repeat it, and give shutdown or reset an explicit path. Keep state internal so unrelated callers cannot write it directly. |
| Dependency shape | Define the collaborator using the smallest callable type or interface the caller actually needs. Use module functions for plain transformations and classes when an instance owns behavior or a lifecycle. |
| Runtime machinery | Prefer ordinary functions, classes, value models, and adapters. Reserve proxies, prototype patching, dynamic code evaluation, and similar runtime mechanisms for a real integration constraint. |

```ts
/** Reads the stored text the report service needs. */
export interface ReportStorage {
  /** Loads the text associated with a stored report identifier. */
  readText(id: string): Promise<string>;
}

/** Serves reports using the storage supplied at startup. */
export class ReportService {
  private readonly storage: ReportStorage;

  /** Receives a storage dependency managed by the caller. */
  constructor(storage: ReportStorage) {
    this.storage = storage;
  }

  /** Loads the stored text for a report identifier. */
  read(id: string): Promise<string> {
    return this.storage.readText(id);
  }
}
```

## 18. Models, schemas, and runtime validation

| Rule | Convention | Example |
| --- | --- | --- |
| Boundary values | Receive unchecked JSON, network responses, configuration, files, storage, and messages as `unknown`. Validate with the repository's schema or a focused parser. A type guard must check what it promises. | A parser validates every field used in `SearchRequest`. |
| Compile-time tools | Use runtime checks to establish facts about external input. `as`, non-null assertion `!`, and `satisfies` are compile-time constructs. | Use `satisfies` to check an owned literal and a parser for incoming JSON. |
| Unknown keys | Make rejection, dropping, or preservation explicit. For a new closed application contract, start by rejecting extra fields. Document a contract requirement for dropping or preserving them, such as compatibility with additive fields. | Strict request schema for an endpoint this service owns. |
| Immutability | Make validated models read-only by default and make deliberate updates by creating a new value. Document a mutable accumulator or shared model's owner and why writes are needed. | `{...settings, limit: 20}` after applying the update rules. |
| Simple and cross-field checks | Put field types, defaults, and simple ranges in the boundary schema. Use a focused check for relationships between fields. Apply domain policies in typed business code. | Positive integer limit in the parser, account cap in the service. |
| Roles and composition | Use `Request`, `Response`, `Result`, `Config`, or `Settings` when it helps callers. Compose smaller contract types. Declare fields in the model and avoid adding them dynamically. | `SearchRequest` containing a focused `SearchFilters` shape. |
| Source of truth | Use schema-derived types where supported to avoid drift between runtime and compile-time checks. Use ordinary interfaces or type aliases for trusted internal values. | A typed service accepts a validated model. |

## 19. Testing

| Rule | Convention |
| --- | --- |
| Organization and names | Use the existing runner. Group related scenarios with the project convention, often `describe`, and name the expected behavior in `it` or `test`. Keep setup outside side-effecting test constructors. |
| Setup and cleanup | Use fixtures or runner hooks when setup genuinely repeats. Scope it to the relevant tests and restore mocks, fake timers, subscriptions, and global changes. |
| Fakes and patches | Use a small typed fake for ordinary dependency replacement. Use a mock when calls matter. Scope stubs or patches to the test and keep the replacement compatible with the real contract. |
| Async doubles | Make a double resolve, reject, or cancel like the real collaborator. Write an async test that awaits the operation with the runner's standard semantics. |
| Error assertions | Assert the expected error type, code, cause, or message according to the public contract. Await rejection assertions. |
| Arrange, act, assert | Separate the three phases in longer tests. Add labels when they improve scanning and keep short tests clear with spacing. |
| Factories | Put shared fixture factories with test support code, using a name such as `createTestRequest`. Keep scenario-specific builders in the test module. |

Exercise new business rules, validation, retries, decorators, transformations, and failure paths. A trivial configuration value or thin forwarding wrapper can be verified through its caller. Include focused coverage with new behavior and exercise affected contracts through their normal entry points.

This Vitest example uses the search boundary below and checks both its result and whether it called the service.

```ts
import {expect, it, vi} from 'vitest';
import {handleSearch} from './search.ts';

it('rejects a limit above policy before calling the service', async () => {
  // Arrange
  const search = vi.fn(() => Promise.resolve(['match']));

  // Act
  const result = await handleSearch({query: 'reports', limit: 51}, search);

  // Assert
  expect(result).toEqual({kind: 'error', code: 'LIMIT_EXCEEDED'});
  expect(search).not.toHaveBeenCalled();
});
```

## 20. Async patterns

| Rule | Convention |
| --- | --- |
| Handlers | Use `async` handlers where the framework expects a promise. Await or return work whose result the caller depends on. Handle a detached promise's rejection even when the call uses `void`. |
| Nonblocking work | Use asynchronous I/O in async handlers. Move expensive synchronous CPU work to the runtime's worker mechanism when it must run off the main thread. An `async` declaration alone leaves synchronous work on its current thread. |
| Task ownership | Name the owner of background work and define its cancellation, completion, rejection, and shutdown. Choose sequential or parallel execution based on ordering and dependencies. Bound large batches. |
| Shared state | Protect state that can interleave across `await` through a single owner or explicit coordination, especially when retries can replay an operation. |
| Cancellation | Pass the caller's `AbortSignal` through APIs that support it. Handle already-aborted signals and stop starting new work once cancelled. Use cancellation explicitly when racing promises that own work. |
| Streaming and cleanup | Keep cleanup with the resource owner. Release streams, subscriptions, timers, and listeners on completion, failure, cancellation, and early iterator exit. Use `finally` or the runtime's disposal contract. |
| Tests | Use controlled promises, signals, or fake timers to exercise cancellation and cleanup. Assert that pending work stops or settles and that resources are released. |

```ts
/** Opens a report stream that observes the signal and owns its cleanup. */
export type OpenReports = (signal: AbortSignal) => AsyncIterable<string>;

/** Yields reports until the source finishes or the caller cancels. */
export async function* readReports(
  openReports: OpenReports,
  signal: AbortSignal,
): AsyncGenerator<string, void> {
  signal.throwIfAborted();
  for await (const report of openReports(signal)) {
    signal.throwIfAborted();
    yield report;
  }
}
```

The source must observe the signal to interrupt a pending read and release its resources on close. Early exit from the `for await...of` loop calls the iterator's `return` method when it has one.
## 21. API boundaries

| Rule | Convention |
| --- | --- |
| Dependency injection | Use the project's framework mechanism where available to supply dependencies once at the entry point. Pass a focused dependency type into reusable code. |
| Request and result | Declare the typed request, response, and failure shapes. Match the repository's HTTP method, status, and structured error convention. Map application results at the transport boundary. |
| Validation tiers | Validate external input shape first. Apply business rules to the resulting typed value. Validate across independent trust boundaries as needed. |
| Events and messages | Reuse literal discriminants, constants, or enums for event names. Validate incoming payloads and keep delivery, acknowledgement, and retry rules in the messaging adapter. |
| Middleware | Add middleware when the actual deployment or security architecture requires common behavior. Keep behavior specific to one endpoint in that endpoint's boundary. |

The transport decodes the search body. The handler validates its shape, applies a maximum search limit, and calls the typed service. The transport maps the result to the repository's response contract, for example HTTP 200 on success and a structured 400 for invalid input or a policy rejection.

```ts
/**
 * @fileoverview Validates search requests and dispatches eligible searches.
 *
 * Produces a typed outcome for the search transport adapter.
 *
 * Centralizes validation and the search limit across transport callers.
 *
 * handleSearch takes the decoded body and a search service from the adapter.
 *
 * The body comes from a JSON decoder and this endpoint owns its field set.
 *
 * The adapter owns response mapping. The service runs the search.
 *
 * The adapter calls handleSearch after decoding each incoming request.
 */

const MAX_SEARCH_LIMIT = 50;

/** A decoded search request with a nonempty query and a positive limit. */
export interface SearchRequest {
  /** Trimmed search text. */
  readonly query: string;
  /** Maximum number of requested matches. */
  readonly limit: number;
}

/** The result passed to the transport adapter. */
export type SearchResult =
  | {readonly kind: 'success'; readonly items: readonly string[]}
  | {readonly kind: 'error'; readonly code: 'INVALID_REQUEST' | 'LIMIT_EXCEEDED'};

/** Validates the decoded JSON object's two allowed fields. */
function parseSearchRequest(body: unknown): SearchRequest | undefined {
  if (typeof body !== 'object' || body === null || Array.isArray(body)) {
    return undefined;
  }
  if (!('query' in body) || !('limit' in body) ||
      !Object.hasOwn(body, 'query') || !Object.hasOwn(body, 'limit') ||
      Object.keys(body).length !== 2) {
    return undefined;
  }
  const {query, limit} = body;
  if (typeof query !== 'string' || typeof limit !== 'number') {
    return undefined;
  }
  const normalizedQuery = query.trim();
  if (normalizedQuery === '' || !Number.isSafeInteger(limit) || limit < 1) {
    return undefined;
  }
  return {query: normalizedQuery, limit};
}

/** Runs valid searches of at most 50 items. Service failures propagate. */
export async function handleSearch(
  body: unknown,
  search: (request: SearchRequest) => Promise<readonly string[]>,
): Promise<SearchResult> {
  const request = parseSearchRequest(body);
  if (request === undefined) {
    return {kind: 'error', code: 'INVALID_REQUEST'};
  }
  if (request.limit > MAX_SEARCH_LIMIT) {
    return {kind: 'error', code: 'LIMIT_EXCEEDED'};
  }
  return {kind: 'success', items: await search(request)};
}
```

## 22. Final check

1. Verify naming, modern types, explicit exported contracts, absence, and variant handling. Keep any suppression narrow and justified.
2. Check function length, nesting, and parameters. Keep pure decisions and caller-owned data easy to reason about, including on retry.
3. Confirm errors are handled where context exists, preserve their cause, and release owned resources. Use the correct log level and keep sensitive data out.
4. Check documentation for modules, classes, functions, methods, properties, and tests. Put the reader's contract in JSDoc and implementation decisions in ordinary comments.
5. Check formatting, import grouping and resolution, and public exports. Review large modules by responsibility and keep reusable imports free of startup work.
6. Confirm getters are cheap, shared state has an owner, and tasks, subscriptions, and streams have explicit cleanup and cancellation where applicable.
7. Trace data from a normal entry point through runtime validation, typed business rules, and the response or event contract. Make unknown-key handling and mutable models deliberate.
8. Run the project's format check, lint, type check, and relevant tests. Cover accepted and invalid input, business rules, and affected failure, retry, or cancellation behavior.
