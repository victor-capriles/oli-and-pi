---
name: rust
description: "Use for writing, refactoring, or reviewing Rust code and tests. Covers portable guidance for ownership, types, traits, imports, errors, logging, testing, documentation, and formatting. Read the current repository's own conventions for project-specific architecture."
---

# Rust Standards

## Goal

Keep Rust code consistent, safe, and understandable — for humans and AI agents alike.

Standardize new code. Normalize existing code only if the user explicitly agrees cleanup is in scope.
Do the task at hand first. If you notice adjacent improvements, explain the scope and get approval before refactoring them.
Never do large style-only rewrites in files you are not already modifying.

## Repository-specific guidance

Read `AGENTS.md`, relevant architecture notes, nearby code and tests, and the project's build and CI configuration. In Cargo workspaces, check the member and root `Cargo.toml`, inherited settings, edition, `rust-version`, enabled features, toolchain pins, and rustfmt and Clippy configuration. Follow the repository's build system, generated-file policy, runtime, and public contracts.

## 1. Shared engineering guidance

Use [Engineering principles](../engineering-principles/SKILL.md) to trace a real caller, identify the owner of each resource, and decide where input becomes valid domain data. Check what callers can observe after an error, early return, or cancellation.

For a reusable library, consider downstream construction, pattern matching, trait implementations, and compatibility. For an application, start with the needs of the callers you can see. A concrete function that takes a slice can be easier to maintain than a generic interface built for hypothetical callers.

## 2. Naming conventions

| Kind | Convention | Example |
| --- | --- | --- |
| Crates, modules, and files | Use short, descriptive `snake_case` identifiers. Match the workspace's package naming scheme. | `search_index`, `page_size.rs` |
| Structs, enums, variants, and traits | Use `UpperCamelCase`. Treat acronyms as words and avoid repeating the enum name in each variant. | `HttpClient`, `LoadState::Ready`, `Read` |
| Errors | Name the operation or domain and use an `Error` suffix. Name variants for failures the caller can distinguish. | `SearchError::InvalidLimit`, `ConfigError::MissingField` |
| Functions, methods, variables, and fields | Use `snake_case`. Let the type or module supply context. | `parse_limit`, `request.user_id` |
| Constants and statics | Use `SCREAMING_SNAKE_CASE`. Include units when the type cannot express them. | `MAX_RESULTS`, `TIMEOUT_MS` |
| Time and units | Prefer a typed duration. Include the unit in names for raw numbers crossing a boundary. | `const TIMEOUT: Duration = Duration::from_secs(5);`, `elapsed_ms` |
| Predicates | Make the condition readable with its receiver. | `is_empty()`, `has_next_page()` |
| Constructors | Use `new` for ordinary construction, `try_new` for fallible construction, and a descriptive name for a distinct source. | `Index::from_path(path)` |
| Conversions | Use `as_` for a cheap view, `to_` for a derived value, and `into_` when consuming the receiver. | `as_slice()`, `to_vec()`, `into_inner()` |
| Extension traits | Give an extension its own purpose and an `Ext` suffix. | `ReaderExt` |
| Type and lifetime parameters | Use short role names. Elide obvious lifetimes and name distinct borrow relationships. | `T`, `R: Read`, `'input`, `'store` |
| Tests | Describe the scenario and observable outcome. | `rejects_oversized_limit_before_search` |

## 3. Typing

Make ownership and validity visible in signatures. Let the compiler infer obvious local types. Add a type when a reader would have to search other files to work out a conversion or collection.

| Rule | Convention | Example |
| --- | --- | --- |
| Read-only inputs | Borrow the view the operation needs. Let callers keep their choice of backing storage. | `&str`, `&[Item]`, `&Path` |
| Mutation | Use `&mut T` for exclusive access. Borrow a mutable slice for in-place operations and a vector when resizing is part of the job. | `fn sort_ids(ids: &mut [u64])` |
| Ownership transfer | Take a value when storing, consuming, or passing ownership onward. | `fn enqueue(&mut self, job: Job)` |
| Distinct domain values | Wrap values that should never be interchangeable. A type alias only gives an existing type another name. | `struct UserId(u64);` and `struct OrderId(u64);` |
| Choices | Model alternatives with an enum. Give each variant exactly the fields it needs. | `enum State { Pending, Ready(Index), Failed(LoadError) }` |
| Numbers | Use `usize` for local indices and lengths. Use explicit widths for wire formats. Check narrowing and signed conversions. | `usize::try_from(offset)?` |
| Time | Use a duration for elapsed time and choose a clock appropriate to the contract. | `Duration::from_secs(5)`, `Instant::now()` |
| Generics | Choose bounds for operations actually used. Put bounds on the method when the rest of the type works without them. | `fn encode(&self, out: &mut impl Write)` |

Start with a single owner and short borrows. Move a value out of a structure when the operation consumes it. Clone when two owners need independent values or when a measured, modest copy avoids a difficult lifetime relationship. Check what the clone shares, especially for handles and reference-counted data.

```rust
fn first_label(labels: &[String]) -> Option<&str> {
    labels.first().map(String::as_str)
}
```

The caller can pass a vector or a slice. The returned view borrows the first string and the empty case is explicit. Return an owned string if the result must outlive the input.

## 4. Absence and pattern matching

| Rule | Convention | Example |
| --- | --- | --- |
| Expected absence | Use `Option<T>` when there is just one useful missing case. Keep a supplied zero distinct from a missing limit. | `limit.unwrap_or(DEFAULT_LIMIT)` |
| Missing vs. failed | Preserve a lookup failure separately from an absent record. | `Result<Option<User>, LookupError>` |
| Optional parsing | Propagate invalid input even if omission is allowed. | `raw.map(str::parse::<u32>).transpose()?` |
| Borrowed options | Inspect a value without consuming its owner. | `name.as_deref()`, `entry.as_mut()` |
| Branches | Use `if let` for one interesting case, `let ... else` for an early exit, and `match` when alternatives have different outcomes. | `let Some(id) = id else { return Ok(None); };` |
| Exhaustiveness | Name variants whose behavior matters. For an external non-exhaustive enum, handle known cases and give future variants a deliberate fallback. | Return an unsupported-kind error if new kinds need explicit support. |

Avoid checking `is_some()` and then extracting with `unwrap()`. Bind the value once. A missing record, an empty payload, and a failed read may require three different responses.

## 5. Expression simplicity

| Rule | Convention | Example |
| --- | --- | --- |
| Return values | Use a tail expression for the ordinary result. Return early for invalid inputs or missing prerequisites. | `if items.is_empty() { return None; }` |
| Branches | Assign a value from an `if` or `match` when each arm computes the same concept. | `let limit = if preview { 5 } else { 50 };` |
| Defaults | Evaluate expensive fallbacks lazily. Default only where the contract permits omission. | `name.unwrap_or_else(default_name)` |
| Transformations | Use `map` for a simple transformation and `and_then` to avoid nested options or results. Name steps that encode decisions. | `user.as_ref().and_then(User::nickname)` |
| Strings | Use `format!` for a new string and `write!` for an existing destination. | `write!(out, "page {page}")?` |
| Arithmetic | Choose the overflow behavior the caller expects. Check computed offsets that can exceed the range. | `index.checked_mul(page_size)` |

```rust
fn page_offset(page: usize, page_size: usize) -> Option<usize> {
    let index = page.checked_sub(1)?;
    index.checked_mul(page_size)
}
```

Here pages start at one. The caller has already checked the page size and treats both an invalid page and an unrepresentable offset as an invalid range.

## 6. Nested helpers, scope, and macros

| Rule | Convention | Example |
| --- | --- | --- |
| Local helpers | Let closures borrow local state. A nested function takes its inputs explicitly. Move shared helpers to the smallest module that owns them. | `let accepts = \|size: usize\| size <= limit;` |
| Captures | Distinguish borrowing, mutation, and ownership transfer. Accept `FnOnce` when a callback runs at most once. | `move \|\| process(job)` transfers the captured job into the closure. |
| Scope | End guards before unrelated work. Use a short block or release a guard explicitly. | `drop(guard);` before waiting for another task. |
| Macros | Start with ordinary functions, types, or traits. For repeated syntax, prefer `macro_rules!`, then a separate generator, and finally a procedural macro. Weigh the cost to navigation, debugging, and refactoring. | `macro_rules! pair { ($x:expr) => {{ let x = $x; (x, x) }} }` for a `Copy` value. |
| Macro contracts | Check argument evaluation count, name resolution, and diagnostics at the call site. | In `pair!(next_id())`, assert that the generator advances once. |

## 7. Iteration and membership idioms

| Rule | Convention | Example |
| --- | --- | --- |
| Access | Borrow for reading, borrow mutably for updates, and consume only when the collection is no longer needed. | `for item in &items`, `for item in &mut items`, `for item in items` |
| Search | Stop at the first answer. | `rows.iter().find(\|row\| row.id == id)` |
| Membership | Use the collection's lookup operation. Build a set when repeated lookups justify it. | `keys.contains(&key)`, `by_id.contains_key(&id)` |
| Map updates | Use the entry API for a lookup followed by insertion or mutation. | `*counts.entry(key).or_default() += 1` |
| Fallible work | Preserve failures when collecting. Only drop invalid items if the caller explicitly expects partial results. | `collect::<Result<Vec<_>, _>>()` |
| Ordering | Choose an ordered collection or sort explicitly when order affects output, tests, or pagination. | `BTreeMap` for sorted keys |
| Readability | Use a loop for several side effects or early exits. Keep iterator chains short enough to follow the data. | `for (index, item) in items.iter().enumerate()` |

For reusable one-pass APIs, consider `IntoIterator` as input and `impl Iterator` as output. A slice gives the caller a clear borrowing contract when the implementation needs random access. Return a collection when the caller needs an owned snapshot.

## 8. Suppression policy

| Rule | Convention | Example |
| --- | --- | --- |
| Fix first | Address the cause while preserving the original behavior. | Replace a redundant clone with a borrow when the caller retains ownership. |
| Scope | Keep compiler and workspace lint levels intact. Put a justified exception on the smallest affected item. | Annotate one callback instead of disabling a lint in `Cargo.toml`. |
| Expected lint | When supported, use `#[expect]` for a specific diagnostic. Investigate an unfulfilled expectation when the code changes. | `#[expect(clippy::too_many_arguments, reason = "Required by the host callback ABI")]` |
| Allowed lint | Use a narrow `#[allow]` if the compiler predates `expect` or the diagnostic depends on the target. Explain why the exception remains necessary. | `#[allow(dead_code)]` on a generated binding with a comment identifying its platform-specific caller. |
| Conditional code | Check the relevant features and target. Fix the generator for generated code. | Gate a test-only helper with `#[cfg(test)]`. |
| Unsafe operations | Prefer safe Rust. Justify any unsafe operation and supply representative benchmarks for a performance claim. | Compare the safe slice implementation with the proposed pointer loop. |

Isolate necessary `unsafe` operations from business logic. Keep the unsafe region small and expose a safe wrapper that enforces the preconditions for every input. Respect the crate's `forbid(unsafe_code)` policy.

Put a `// SAFETY:` comment immediately above each unsafe block and `unsafe impl`. Explain which facts make the operation sound or establish the trait's guarantees. Check alignment, initialization, aliasing, lengths, validity, and lifetimes where relevant. For unsafe functions and traits, document the caller's or implementer's obligations under `# Safety`.

## 9. Function design

| Rule | Convention |
| --- | --- |
| Length | Aim for 40–50 lines or fewer. For longer functions, split independent decisions or explain why the steps belong together. Keep a clear, exhaustive `match` together when splitting it would obscure the cases. |
| Parameters | Aim for at most five parameters excluding `self`. Group related options in a named struct. Preserve required trait and framework signatures. |
| Nesting | Target three levels and stay within four unless a concrete constraint requires more. Count nested decisions, not sibling `match` arms. |
| Guards | Use `?`, `let ... else`, early returns, and `continue` to keep the ordinary path visible. |
| Input ownership | Borrow inputs that a retry must reuse. Make consuming or mutating input explicit in the signature and document the state left behind on failure. |
| Responsibility | Separate parsing, policy, and I/O when they have different failure modes or can be checked independently. |
| Arguments | Use named fields for related inputs. Replace a positional flag with an enum when a caller cannot tell what `true` means. |
| Flexible inputs | Consider `impl Into<T>` when a library needs an owned value and callers commonly supply several convertible types. Weigh convenience against inference problems and extra generated code. In application code, prefer a concrete input or a borrow. |
| Results | Use a named struct for several related results. A tuple is useful for a familiar pair such as a key and value. |
| Methods | Put operations on the type whose invariants they maintain. Use a free function for behavior with no natural receiver. |
| Traits | Prefer an inherent method for behavior specific to one type. Introduce a trait for a contract that callers actually need. Use standard traits such as `FromStr` or `TryFrom` when their semantics fit. |
| Extension traits | Prefer extensions maintained by the owner of the original type. For a foreign type, justify the benefit of adding methods and check for name collisions with existing or future methods. A local helper often suffices. |
| Dispatch | Prefer generic inputs for reusable library functions. Choose `dyn Trait` for runtime selection or heterogeneous collections when the trait supports it. |
| Return values | Use `#[must_use]` when ignoring the result defeats the operation or loses critical information. Annotate the type when this applies to every producer, as with a lazy computation. A return type such as `Result` already warns callers. |
| Constant functions | Declare a public function `const fn` only if you can maintain that guarantee. Removing `const` can break callers that evaluate it at compile time. |
| Operators | Overload operators only when the operation has the expected mathematical or logical meaning. Use a named method for domain actions such as merging two configurations. |

A guard can separate a missing record from an invalid field without nesting the rest of the operation.

```rust
fn first_port(lines: &[&str]) -> Result<Option<u16>, std::num::ParseIntError> {
    let Some(line) = lines.first() else {
        return Ok(None);
    };
    let port = line.trim().parse::<u16>()?;
    Ok(Some(port))
}
```

Derive traits when the generated behavior matches the type's contract. For public types, check what downstream callers can rely on before adding an implementation.

| Trait | When to implement it |
| --- | --- |
| `Copy` | Use for values that can be duplicated implicitly at little cost and are likely to stay that way. Small fieldless error enums are good candidates. |
| `Clone` | Support explicit duplication when it has a clear meaning. For resource handles, document whether clones share the underlying resource. |
| `Default` | Provide a meaningful starting value for options and types with a zero-argument `new()`. Avoid inventing a default for a validated identifier. |
| `PartialEq`, `Eq` | Define which fields determine equality. Add `Eq` only when every value equals itself, a property floating-point NaN lacks. |
| `PartialOrd`, `Ord` | Use partial ordering when values can be incomparable. Reserve `Ord` for a total order consistent with equality. |
| `Hash` | For hash map keys, implement `Eq` and `Hash` together. Equal keys must hash identically, including when a custom comparison ignores some fields. |
| `From`, `TryFrom` | Use `From` for an infallible conversion and `TryFrom` when validation can fail. If `From` is a primary construction path, expose a discoverable constructor such as `from_bytes` and share the implementation. |

## 10. Error handling

| Situation | Convention | Example |
| --- | --- | --- |
| Expected miss | Return `None` if the caller needs no explanation for a missing value. | `rows.first()` |
| Recoverable failure | Preserve distinctions that change the response or retry decision. | `Result<Option<User>, LookupError>` |
| Propagation | Use `?` when no local recovery is needed. Add context at the layer that knows the operation. | `let bytes = std::fs::read(path)?;` |
| Error types | Prefer a typed public library error. When wrapping a cause, expose it through `Error::source` where appropriate. | `read_config().map_err(ConfigError::Read)?` for a variant carrying the source. |
| Recovery | Match only the failures covered by a fallback. Propagate permission and I/O errors when defaulting a missing file. | `Err(e) if e.kind() == io::ErrorKind::NotFound => Ok(defaults)` |
| Broken invariant | Express the invariant through types or pattern matching first. Where a panic is appropriate, explain why success is required. | `entries.last().expect("initial entry is retained")` |
| Cleanup | Let guards release resources on early returns. Explicitly flush, close, or commit when failure must reach the caller. | `writer.flush()?;` |

Return errors for malformed requests and ordinary I/O failures. A failed parse must not silently become the default when only an omitted value should receive it.

Avoid introducing [`std::panic::catch_unwind`](https://doc.rust-lang.org/std/panic/fn.catch_unwind.html) unless an established project boundary specifically requires it. It catches only unwinding panics. With `panic = "abort"`, the process terminates before recovery code can run.

```rust
use std::num::ParseIntError;

fn parse_limit(raw: Option<&str>) -> Result<Option<u32>, ParseIntError> {
    raw.map(str::parse::<u32>).transpose()
}
```

This preserves three outcomes. Omission gives `Ok(None)`, a valid number gives `Ok(Some(value))`, and malformed input gives `Err(...)`. The caller decides which values the service supports.

## 11. Logging

Use the project's existing facade. These examples show alternatives for projects using `tracing` or `log`. Emit each event through one of them. Let the executable initialize the subscriber or logger and choose filters and output.

| Level | Use | Example |
| --- | --- | --- |
| TRACE | Fine-grained decisions during a focused investigation. | `tracing::trace!(page, "Fetching page")` |
| DEBUG | Internal state useful for diagnosis. | `log::debug!("Filtered {count} candidates")` |
| INFO | A significant outcome or business milestone. | `tracing::info!(result_count, elapsed_ms, "Search completed")` |
| WARN | An unexpected condition the application handled. | `tracing::warn!(attempt, "Catalog timed out, using cache")` |
| ERROR | An operation failed and needs attention. Include only safe diagnostic details. | `log::error!("Search failed with code {error_code}")` |

| Rule | Convention | Example |
| --- | --- | --- |
| Targets | Keep the component name stable. Use the module path by default and put per-request context in fields. | `tracing::info!(target: "catalog", %request_id, "Refresh completed")` |
| Boundaries | Record outcomes where the application decides to retry, fall back, or stop. Avoid reporting the same failure from every helper. | Log a handled timeout where the cache fallback is chosen. |
| Error context | Preserve causes as errors propagate. Use the project's error reporter for a sanitized cause chain. Display formatting alone may show only the outer error. | `tracing::error!(error = %safe_error, "Index update failed")` |
| Sensitive data | Check both `Display` and `Debug` output. Exclude secrets, tokens, personal data, and raw payloads at every level. | Record `payload_bytes` and an approved request ID. |
| Volume | Summarize loops. Reserve per-item events for a bounded diagnostic trace. | `tracing::info!(accepted, rejected, "Import finished")` |
| Cost | Gate expensive diagnostic work at the same target and level as the event. | `if log::log_enabled!(log::Level::Debug) { log::debug!("{:?}", safe_summary()); }` |
| Async spans | Reuse existing spans. Instrument a future so the span follows its polls. A [span guard](https://docs.rs/tracing/latest/tracing/struct.Span.html) held across `.await` can attribute unrelated work to that span. | With `tracing::Instrument` in scope, use `search().instrument(span).await`. |
| CLI output | Keep machine-readable results on the command's designated output stream. Route diagnostics through the configured logger. | A JSON export remains valid when verbose logging is enabled. |

## 12. Documentation

Write for maintainers and agents who need to use the code without reconstructing the implementation. Document new or materially changed contracts. A useful sentence can be enough for a simple item.

| Item | Convention |
| --- | --- |
| Crate or module | Use `//!` for purpose, invariants, a normal entry point, and relationships that a reader cannot infer from item names. |
| Public types and traits | Use `///` for meaning, valid construction, and what implementers must guarantee. Link to related items with rustdoc links. |
| Functions and methods | Describe the observable effect, ownership of resources, units, and any ordering or cancellation guarantee that matters. |
| Internal helpers | Explain a constraint, unit, or side effect that a maintainer could miss. Avoid repeating a self-explanatory name. |
| Trait implementations | Put shared guarantees on the trait. Document additional behavior or restrictions on the implementing type where callers can find them. |
| Accessors | Explain the value's units, borrowing or locking behavior, and whether access clears or replaces stored state. |
| Tests | Name the scenario and outcome. Explain a non-obvious fixture, reproduction, or timing constraint near the setup. |
| Errors and panics | Explain recoverable failures under `# Errors`. Document panic conditions under `# Panics`, including any inputs that trigger them. |
| Lifetimes | Let names and signatures explain ordinary borrows. Add `# Lifetimes` when callers need extra context, such as why captured data must outlive a thread scope. |
| Examples | Use runnable doctests for public usage. Keep imports and setup realistic. Use `no_run` for examples that should compile but require an external service. |
| Deprecations | Pair `#[deprecated]` with a replacement and a migration note. Link to the replacement in rustdoc. |
| Implementation | Use ordinary comments for a non-obvious choice, safety argument, or workaround. Keep them close to the code they explain. |
| Follow-ups | Follow the repository's TODO format. Include the owner or issue and the condition for removal, such as `// TODO(#42): Remove the alias once v1 clients retire.` |

```rust
/// Returns the first nonempty line, with surrounding whitespace removed.
///
/// The result borrows from the original input. Blank input returns `None`.
pub fn first_entry(input: &str) -> Option<&str> {
    input.lines().map(str::trim).find(|line| !line.is_empty())
}
```

### Substantive module overviews

Begin with the module's responsibility. Explain what it produces, why the rule belongs here, and how the main entry point works. Identify the caller, when it runs, input assumptions, and where responsibility passes to the next component. Keep the overview focused on facts that a list of items cannot convey.

At the top of a search module, before imports and declarations:

```rust
//! Validates search limits before a request reaches the catalog.
//!
//! The HTTP adapter calls this module after decoding the query string.
//! It passes an absent limit separately from an empty or malformed value.
//! This keeps both HTTP and batch callers on the same limit policy.
//!
//! The handler defaults an omitted limit to 10. Only values from 1 through
//! 50 reach the search service. The service owns catalog I/O, and each
//! adapter maps failures to its own response format.
```

## 13. Code formatting

| Rule | Convention |
| --- | --- |
| Formatter | Use the repository's pinned rustfmt and edition. In a Cargo project, use `cargo fmt --check` to check formatting without rewriting source files. |
| Google baseline | Aim for 100 columns, lowercase hexadecimal digits such as `0xdead_beef`, and formatted macro matchers where supported. Escape invisible characters in literals, for example `\u{200d}` for a zero-width joiner. Stay on the project's toolchain even if a formatter setting is unavailable. |
| Scope | Keep changes local. Check the diff after formatting, especially in a workspace or a module with children. |
| Exceptions | Preserve deliberate layout only when formatting would obscure the structure of the data. Limit a justified `#[rustfmt::skip]` to the affected item. |
| Lints | Run the configured Clippy checks for the relevant packages, features, and targets. Inspect a suggested change for effects on ownership, allocation, and errors before applying it. |
| Compatibility | Default to stable Rust. Check new syntax, attributes, and library methods against the minimum supported compiler. Introduce an unstable feature only when the project permits it and a documented requirement rules out a stable solution. |

## 14. File layout, imports, and exports

| Rule | Convention | Example |
| --- | --- | --- |
| Organization | Name a leaf module for its central concept. Keep a parent that mainly groups children focused on declarations and re-exports. | `page_size.rs` defines `PageSize`. |
| Visibility | Start private. Widen access only as far as the actual callers need. | `pub(super)`, `pub(crate)`, `pub` |
| Hidden items | Treat another crate's `#[doc(hidden)]` items as private even when the compiler permits access. | Call the documented API that owns the helper. |
| Grouping | Group imports from one module together. Keep each import list flat and let the configured formatter order it. | `use std::io::{BufRead, Write};` |
| Functions | Import the module and qualify free functions when the module clarifies their origin. | `use std::fs;` then `fs::read(path)` |
| Types | Import types directly. Qualify or alias a common name if the source would be ambiguous. | `use std::path::Path;`, `io::Error` |
| Traits | Keep a trait used by just one function in that function's scope when practical. | `use std::fmt::Write;` inside a rendering helper |
| Globs | Prefer named imports. A local test module can use `use super::*;` to exercise its parent. | Keep test imports inside `#[cfg(test)]`. |
| Re-exports | Preserve documented public paths through internal moves. Check whether a re-export exposes an implementation dependency. | `pub use page_size::PageSize;` |

Avoid splitting a crate solely to meet a size target. Check dependency direction, compilation boundaries, and which parts other crates actually reuse. Keep example layouts consistent with the surrounding project.

## 15. Entry points and startup side effects

| Rule | Convention | Example |
| --- | --- | --- |
| Executables | Read configuration, initialize logging, construct dependencies, and map errors to exit codes at the entry point. | `fn main() -> std::process::ExitCode` |
| Libraries | Let callers choose runtimes and global policies. Keep reusable behavior testable without process setup. | `fn run(config: &Config, out: &mut impl Write) -> io::Result<()>` |
| Initialization | Make startup work explicit. Avoid hiding fallible I/O in a getter or running it before `main`. | `let client = Client::connect(&config)?;` |
| Build scripts | Declare inputs, respect host and target differences, and write generated files under `OUT_DIR`. | `println!("cargo:rerun-if-changed=schema.json");` in `build.rs` |
| Shutdown | Give a named owner responsibility for stopping workers, draining queues, and reporting failures. | `workers.shutdown().await?;` |

## 16. Properties and accessors

| Operation | Convention | Example |
| --- | --- | --- |
| Read | Return a cheap copy or a borrowed view. Keep invariant-bearing fields private. | `fn name(&self) -> &str` |
| Edit | Return a mutable reference only when any permitted mutation keeps the object valid. | `fn items_mut(&mut self) -> &mut [Item]` |
| Scoped access | Use a closure when a borrow must end with a lock or a `RefCell` guard. If both forms exist, distinguish read-only and mutable access. | `with_items(f)`, `with_mut_items(f)` |
| Collection size | Pair a public `len()` with `is_empty()`. Make both agree on what counts as an element. | `items.is_empty()` |
| Take | Leave the owner in a documented valid state. | `fn take_job(&mut self) -> Option<Job>` |
| Replace | Signal whether the caller receives the previous value. | `replace_config(config)` |
| Validate | Expose a fallible domain operation for changes subject to rules. | `try_set_limit(limit)` |
| Load | Make allocation, I/O, or blocking work clear at the call site. | `load_profile(id)`, `fetch_page().await` |

A getter that returns a borrow must keep its backing data alive. A scoped accessor can return the closure's result while keeping the guard private. If the callback runs under a lock, keep it short and check whether it can re-enter the same lock.

## 17. Shared state and services

| Rule | Convention |
| --- | --- |
| Ownership | Prefer a single owner and pass references to collaborators. Use shared ownership when independent lifetimes make borrowing impractical. |
| Sharing | Use `Rc` for shared ownership on one thread and `Arc` when thread-safe reference counting is needed. The inner value still needs the required thread-safety properties. |
| Mutation | Use ordinary mutable access first. Check for overlapping borrows with `RefCell`, and keep lock scopes small when sharing mutable state across threads. |
| Invariants | Protect the entire read-modify-write decision. Establish a consistent lock order when more than one lock is necessary. |
| Poisoning | A panic may have interrupted a shared update. Propagate the lock error or fail according to the project's policy. Avoid automatically extracting the guard with `PoisonError::into_inner` and continuing with potentially inconsistent state. |
| Lifetime | Avoid strong reference cycles. Use a weak link for a back-reference that should not keep its owner alive. |

```rust
use std::sync::Mutex;

fn drain_pending(pending: &Mutex<Vec<String>>) -> Vec<String> {
    let mut jobs = pending
        .lock()
        .expect("queue updates must preserve invariants");
    std::mem::take(&mut *jobs)
}
```

The example assumes a poisoned queue is fatal. The caller owns the returned jobs and processes them after the guard drops. If a failed attempt must put jobs back, define that recovery behavior explicitly before removing them.

## 18. Models, schemas, and runtime validation

| Rule | Convention | Example |
| --- | --- | --- |
| External shape | Decide how omission, null, unknown keys, and malformed input differ. Use strict decoding only when the protocol requires it. | `#[serde(deny_unknown_fields)]` for a closed configuration schema. |
| Domain type | Validate once at construction. Keep fields private when writes must preserve bounds or relationships. | `struct SearchLimit(u32);` |
| Conversion | Use checked conversions at boundaries. Check cross-field relationships after parsing both fields. | `SearchLimit::try_from(value)?`, `start <= end` |
| Deserialization | Keep derived deserialization from bypassing validation. With Serde, decode a wire type first or route input through [a checked conversion](https://serde.rs/container-attrs.html). | `#[serde(try_from = "u32")]` requires a `TryFrom<u32>` error that implements `Display`. |
| Compatibility | Verify field names, defaults, and enum tags against old payloads. Test serialization as well as decoding. | `#[serde(rename = "pageSize", alias = "limit")]` reads the old key and writes the new one. |
| Public enums | Default to `#[non_exhaustive]` for new enums shared across teams when variants may grow. Keep a closed set when exhaustive matching is intentional. | Handle future error variants with an explicit fallback. |
| Public structs | Prefer `#[non_exhaustive]` for evolving structs with public fields. External callers then need a constructor. Keep literal construction when the field set is fixed or callers depend on that syntax. | Offer `SearchOptions::new()` for external callers. |

Review existing callers before changing exhaustiveness. Adding `#[non_exhaustive]` to a published enum or an externally constructible struct can break downstream code.

The search example below has two stages. The transport parses an optional number. The domain constructor requires a limit from 1 through 50, including both endpoints. A raw `u32` cannot enforce that range by itself.

## 19. Testing

| Rule | Convention |
| --- | --- |
| Location | Use the project's runner. Put private behavior tests in a `#[cfg(test)]` module, public integration scenarios under `tests/` in Cargo projects, and usage examples in doctests. |
| Scenarios | Exercise a normal path, relevant limits, and failure cases. Test the public effect of a refactor or bug fix through the affected caller. |
| Arrange, act, assert | Separate setup, the operation, and its observable outcome. Use spacing for short cases and labels when several steps could obscure the action. |
| Fixtures and factories | Keep scenario inputs in the test. Extract a factory when setup repeats, and return a fresh value so parallel tests do not share mutable state. |
| Assertions | Prefer comparisons that show expected and actual values. Add context for table-driven inputs. Use `matches!` when only the variant matters. |
| Dependencies | Use a closure or small fake for ordinary substitutions. Observe calls when making or avoiding a side effect is part of the contract. |
| Async doubles | Model pending work, completion, and failure. Use a channel or barrier to control when a fake responds. A permanently ready future cannot expose a cancellation race. |
| Async execution | Use the project's runtime test harness. Await the operation and account for spawned tasks before assertions or teardown. Prefer controlled clocks and explicit signals to sleeps. |
| Isolation | Keep temporary paths, ports, clocks, and service state independent across concurrent tests. Ensure cleanup on early returns. |
| Features | Exercise the feature combinations and targets the project supports. Some features are mutually exclusive. Follow CI before assuming `--all-features` is meaningful. |

These tests use the search boundary in section 21. The rejected request must never reach the search service. The last test checks that an omitted limit and an explicit upper bound both reach it with the intended values.

```rust
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rejects_invalid_limit_before_search() {
        for limit in ["", "abc", "-1", "0", "51", "4294967296"] {
            let result = handle_search(Some(limit), |_| panic!("unexpected search"));
            assert_eq!(result, Err(SearchError::InvalidLimit), "limit = {limit}");
        }
    }

    #[test]
    fn preserves_service_errors() {
        let result = handle_search(Some("1"), |_| Err(SearchError::Unavailable));
        assert_eq!(result, Err(SearchError::Unavailable));
    }

    #[test]
    fn passes_default_and_maximum_limits_to_search() {
        for (input, expected) in [(None, 10), (Some("50"), 50)] {
            let result = handle_search(input, |limit| {
                assert_eq!(limit.value(), expected);
                Ok(vec![String::from("match")])
            });
            assert_eq!(result, Ok(vec![String::from("match")]));
        }
    }
}
```

## 20. Async patterns

| Rule | Convention |
| --- | --- |
| Runtime | Follow the project's executor and feature configuration. Keep runtime creation at the application's entry point. |
| Lifetimes | Await work in the caller when it borrows local data. Spawn only when independent scheduling is needed. Check the executor's `Send` and lifetime requirements. |
| Blocking work | Move blocking I/O or long CPU work off executor threads using the project's supported mechanism. |
| Locks | Finish synchronous state access before `.await`. When an async lock must span a suspension, check contention, reentrancy, and cancellation behavior. |
| Cancellation | Identify the last durable action before each suspension. Dropping a future may leave external work in progress. Make retries safe for that state. |
| Backpressure | Bound concurrent work and queue growth. Decide how the producer responds when consumers fall behind. |
| Completion | Observe task failures and distinguish a failed task from an error returned by the operation. Define who cancels or joins outstanding work on shutdown. |
| Streaming and cleanup | Define who stops accepting input and whether buffered work is drained or discarded. Test early exit and make any required asynchronous cleanup explicit. |

A timeout while publishing a message may mean the acknowledgement was lost. Before retrying, use the service's existing deduplication or reconciliation mechanism. Test the outcome when cancellation happens after the write.

For a project already using Tokio, this worker finishes queued records during an orderly shutdown. The [receiver](https://docs.rs/tokio/latest/tokio/sync/mpsc/struct.Receiver.html) stops accepting new reservations and drains accepted work. Producers must release any outstanding permits before the drain can finish.

```rust
use tokio::sync::mpsc;

/// Drains accepted records in arrival order during shutdown.
async fn finish_batch(mut input: mpsc::Receiver<u32>) -> Vec<u32> {
    input.close();
    let mut records = Vec::new();
    while let Some(record) = input.recv().await {
        records.push(record);
    }
    records
}

#[tokio::test]
async fn shutdown_drains_queued_records_and_rejects_new_sends() {
    let (sender, receiver) = mpsc::channel(2);
    sender.send(7).await.expect("receiver is alive");
    sender.send(9).await.expect("receiver is alive");

    let records = tokio::time::timeout(std::time::Duration::from_secs(1), finish_batch(receiver))
        .await
        .expect("shutdown must finish while the sender is still alive");

    assert_eq!(records, [7, 9]);
    assert!(sender.send(11).await.is_err());
}
```

This example uses Tokio's `sync`, `macros`, `rt`, and `time` features. The sender stays alive during the drain, so removing `input.close()` would leave the receiver waiting. The timeout bounds the test. For a service with a shutdown deadline, define what happens to unfinished records if the deadline expires.

## 21. API boundaries

| Rule | Convention |
| --- | --- |
| Ingress | Parse the transport representation first. Distinguish invalid syntax, an omitted option, and an out-of-range value. |
| Domain policy | Convert raw values to validated types before dispatching work. Reuse the same conversion for every entry point with the same contract. |
| Failures | Preserve distinctions the caller can act on. Map internal errors to the project's public response at the outer boundary and keep internal diagnostics private. |
| Dependencies | Give the handler only the capabilities it uses. A single callback can make a one-operation boundary testable without a service hierarchy. |
| Events and messages | Reuse the protocol's event tags and validate the payload before dispatch. Keep acknowledgement, redelivery, and deduplication decisions in the messaging adapter. |
| Middleware | Use the project's middleware for behavior shared across routes, such as request tracing. Keep endpoint-specific rules such as the allowed search limit in the handler or domain type. |
| Interop | At foreign interfaces, document who allocates, frees, and may retain each value. Check nullability, encoding, lengths, and how failures cross the boundary. |

This Rust 2021 example uses `parse_limit` from section 10. The API reports malformed and out-of-range values as the same client error. Only a missing limit receives the default. The service receives a validated value and its own failure passes through unchanged.

```rust
const DEFAULT_LIMIT: u32 = 10;
const MAX_LIMIT: u32 = 50;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum SearchError {
    InvalidLimit,
    Unavailable,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct SearchLimit(u32);

impl TryFrom<u32> for SearchLimit {
    type Error = SearchError;

    fn try_from(value: u32) -> Result<Self, Self::Error> {
        if (1..=MAX_LIMIT).contains(&value) {
            Ok(Self(value))
        } else {
            Err(SearchError::InvalidLimit)
        }
    }
}

impl SearchLimit {
    fn value(self) -> u32 {
        self.0
    }
}

fn handle_search(
    raw_limit: Option<&str>,
    search: impl FnOnce(SearchLimit) -> Result<Vec<String>, SearchError>,
) -> Result<Vec<String>, SearchError> {
    let parsed = parse_limit(raw_limit).map_err(|_| SearchError::InvalidLimit)?;
    let limit = SearchLimit::try_from(parsed.unwrap_or(DEFAULT_LIMIT))?;
    search(limit)
}
```

## 22. Final check

1. Check the edition, minimum compiler version, and supported features. Confirm any unstable feature has a project-specific justification.
2. Check names, length, parameters, nesting, borrows, and copy costs. Verify trait bounds serve a caller and equality, ordering, and hashing agree.
3. Check missing values, error propagation, panics, and cleanup. Avoid relying on panic recovery or using poisoned data. Check log levels, sensitive fields, and duplicate events.
4. Verify the need for unsafe code, any performance evidence, and the safety argument for each block or implementation. Keep lint exceptions narrow and justified.
5. Check module overviews, rustdoc contracts, formatting, imports, and visibility. Verify downstream construction, exhaustive matches, compile-time calls, and ignored results.
6. Confirm who owns cleanup for locks, scoped callbacks, tasks, and streams. Exercise cancellation, early exit, and retries when they affect the change.
7. Trace valid and invalid inputs through the boundary. Check wire compatibility, service failures, and message acknowledgement where relevant. Verify that tests observe the behavior through the affected caller.
8. For implementation work, run the project's quality command and uncovered checks. In a Cargo project these may include `cargo fmt --check`, `cargo clippy`, and [`cargo test`](https://doc.rust-lang.org/cargo/commands/cargo-test.html) for the affected packages. Report any verification gaps. During a read-only review, distinguish observed results from checks you recommend.
