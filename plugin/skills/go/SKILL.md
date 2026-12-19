---
name: go
description: "Use for writing, refactoring, or reviewing Go (Golang) code and tests. Covers portable guidance for types, interfaces, imports, errors, logging, testing, documentation, concurrency, and formatting. Read the current repository's own conventions for project-specific architecture."
---

# Go Standards

## Goal

Keep Go code consistent, safe, and understandable — for humans and AI agents alike.

Standardize new code. Normalize existing code only if the user explicitly agrees cleanup is in scope.
Do the task at hand first. If you notice adjacent improvements, explain the scope and get approval before refactoring them.
Never do large style-only rewrites in files you are not already modifying.

## Repository-specific guidance

Read `AGENTS.md`, relevant architecture notes, nearby code and tests, and the project's build and CI configuration. Check the owning `go.mod`, any `go.work`, the language and toolchain versions, build tags, supported platforms, generated files, and lint settings. Follow the repository's existing dependency, vendoring, logging, and public API conventions.

## 1. Shared engineering guidance

Use [Engineering principles](../engineering-principles/SKILL.md) to trace a real caller. Identify where raw input becomes a valid value, who owns mutable data, which errors callers handle, and how work stops when the caller leaves.

Start with a concrete function or type. Add an interface, type parameter, goroutine, or package when it solves a present problem. Check whether a caller can safely reuse its input after a failed attempt.

## 2. Naming conventions

| Kind | Convention | Example |
| --- | --- | --- |
| Packages | Choose a short, lowercase name that gives meaning to its exported identifiers. Avoid underscores, vague utility packages, and repeated package names. | `catalog.Client`, `search.New` |
| Files | Follow adjacent files. Respect build constraints and special suffixes. | `search.go`, `search_test.go`, `store_windows.go` |
| Types and functions | Use MixedCaps. The first letter controls export. Read the name together with its package or receiver. | `ParseLimit`, `readConfig`, `client.Search` |
| Initialisms | Keep familiar initialisms together. Lowercase a leading all-caps initialism in an unexported name. Preserve conventional mixed case where possible. | `userID`, `urlPath`, `HTTPClient`, `gRPCClient` |
| Receivers | Use the same short abbreviation for each method of a type. Omit an unused receiver name. | `func (c *Client) Close() error` |
| Variables | Keep names short in a small scope and descriptive across a larger one. Check for accidental shadowing with `:=`. | `i`, `ctx`, `err`, `remainingAttempts` |
| Constants | Apply the same capitalization rules as for variables. Let the type express units where possible. | `const retryDelay = 2 * time.Second` |
| Booleans | Use an affirmative name that reads naturally in a condition. | `ready`, `hasNextPage`, `ok` |
| Constructors | Prefer `New` for the package's main type. Name alternatives by the distinction the caller makes. | `catalog.New(cfg)`, `catalog.NewFromFile(path)` |
| Interfaces | Name a small capability for its behavior. Use a conventional name only when the full contract matches. | `io.Reader`, `TokenSource` |
| Errors | Use `Err` for sentinel variables and an `Error` suffix for concrete types. | `ErrInvalidLimit`, `ConfigError` |
| Tests | Start with the operation or behavior. Give subtests names that distinguish the inputs or outcomes. | `TestSearchLimit`, `"explicit zero"` |

## 3. Typing

Choose the type that expresses the caller's contract. A value copy of a struct can still share storage through a slice, map, pointer, or interface field.

| Rule | Convention | Example |
| --- | --- | --- |
| Zero values | Make the zero value useful when practical. Use `var` to make that intent clear. | `var buf bytes.Buffer`, `var ids []int` |
| Initialization | Use `:=` when the value makes its type clear. Use keyed literals for data structures, especially across packages. | `cfg := Config{Timeout: time.Second}` |
| Domain types | Use a defined type to distinguish concepts or attach methods. Reserve aliases for deliberate identity, such as a package migration. | `type UserID int64`, `type OldID = account.ID` |
| Numbers | Use `int` for local indices and lengths. Check range before narrowing an external value or converting to unsigned. | `strconv.ParseUint(raw, 10, 32)` |
| Time | Use `time.Time` for an instant and `time.Duration` for elapsed time. Name the unit at numeric boundaries. | `time.Since(start)`, `elapsedMillis := elapsed.Milliseconds()` |
| Randomness | Use `crypto/rand` for unpredictable values such as keys and tokens. Reserve deterministic generators for uses such as repeatable simulations. | `crypto/rand.Read` fills a byte slice. |
| Pointers | Pass values when copying is safe and cheap. Use pointers for identity, mutation, or meaningful absence. | `func (c *Counter) Add(n int)` |
| Receivers | Consider the method set, copying cost, and mutation together. Keep the receiver choice consistent where practical. | A struct containing `sync.Mutex` needs pointer receivers. |
| Interfaces | Define a small interface where the behavior is consumed. Return a concrete type unless callers benefit from an abstraction. | `func WriteReport(w io.Writer, rows []Row) error` |
| Generics | Use type parameters for a real operation shared by multiple types. Choose the narrowest constraint needed and show how to call exported generic APIs. | `func Keys[K comparable, V any](m map[K]V) []K` |
| Dynamic values | Prefer concrete wire shapes. When dynamic input is intrinsic, narrow `any` with a type switch or checked assertion. | `s, ok := value.(string)` |
| Copying | Check all nested references when a caller expects an independent result. Document whether the function borrows, mutates, or retains input. | `slices.Clone(rows)` copies the slice elements shallowly. |

A small consumer can use an existing standard interface. This helper reports a failed write to its caller, which owns the writer and its lifetime.

```go
func writeCount(w io.Writer, count int) error {
	_, err := fmt.Fprintf(w, "results=%d\n", count)
	return err
}
```

## 4. Zero values and absence checks

| Rule | Convention | Example |
| --- | --- | --- |
| Presence | Preserve the distinction between an absent key and a supplied zero when applying defaults. | `limit, present := limits[id]` |
| Slices | Use length to test emptiness. Prefer a nil slice until an external contract requires an allocated empty slice. | `if len(rows) == 0` |
| Maps | Reading a nil map is valid. Allocate before assigning entries. | `counts := make(map[string]int)` |
| Interfaces | An interface holding a typed nil pointer still has a dynamic type. Return literal `nil` for a successful error result. | `return value, nil` |
| Channels | A nil channel disables its case in a `select`. A closed channel yields the zero value once drained. Check the second result when closure matters. | `job, ok := <-jobs` |
| Optional fields | Use a pointer or explicit presence type when the zero value carries information. Decide how explicit null differs from omission. | `Enabled *bool` can represent a supplied `false`. |

A map lookup with one result would collapse two distinct inputs here. The caller can still reject an explicit zero after applying the default.

```go
func limitFor(limits map[string]int, name string) int {
	if limit, ok := limits[name]; ok {
		return limit
	}
	return defaultLimit
}
```

## 5. Expression simplicity

| Rule | Convention | Example |
| --- | --- | --- |
| Guards | Check failure conditions early. Keep the successful path at the outer indentation level. | `if err != nil { return err }` |
| Scope | Use a short initializer if the value belongs only to the condition and its branches. | `if err := validate(cfg); err != nil { return err }` |
| Assignment | Check which variable a nested declaration updates. Use assignment when a later return or deferred function needs the outer value. | `result, err = load(ctx)` |
| Choices | Use a switch for related alternatives. Go cases terminate by default. Label a break when the enclosing loop must end. | `case errors.Is(err, fs.ErrNotExist):` |
| Strings | Use `+` for simple concatenation, formatting for structured output, and a builder for repeated assembly. | `fmt.Sprintf("page %d", page)`, `b.WriteString(part)` |
| Formatting values | Use `%q` for a safe string whose delimiters or escaping help diagnosis. Avoid printing sensitive values. | `fmt.Errorf("unknown mode %q", mode)` |

## 6. Nested helpers, scope, and deferred work

| Rule | Convention | Example |
| --- | --- | --- |
| Local helpers | Use a closure for a short operation with meaningful captures. Give a reusable or independent decision a package-level name. | `accept := func(n int) bool { return n <= limit }` |
| Captures | Check which values a callback observes when it eventually runs. Pass an explicit argument when a snapshot is required. | `go func(id int) { process(id) }(id)` |
| Loop variables | Check the module's language version. From Go 1.22, loop variables declared by the loop are per iteration. Assignment to an existing variable still reuses it. | Compare `for _, v := range values` with `for _, v = range values`. |
| Defer | Register cleanup after successful acquisition. Deferred call arguments are evaluated immediately. Use a closure to observe a later value. | `defer cancel()`, `defer func() { observe(count) }()` |
| Resource scope | A defer runs when the containing function returns. Put each iteration's resource lifetime inside a helper if resources must be released promptly. | `readFile(path)` opens and closes one file. |
| Callbacks | Define whether the callback can block, re-enter, or retain data. Release locks before calling user code when the contract permits. | Copy a subscriber list under the lock, then notify subscribers. |

## 7. Iteration and membership idioms

| Rule | Convention | Example |
| --- | --- | --- |
| Range | Use the shortest form that supplies the data needed. | `for i := range rows`, `for _, row := range rows` |
| Mutation | A range value is a copy. Use the index to update the original element or take its address. | `rows[i].Ready = true`, `&rows[i]` |
| Membership | Use a map for repeated keyed lookups. A short slice can be clearer for a small fixed list. | `_, found := seen[id]`, `slices.Contains(ids, id)` |
| Ordering | Map iteration order is unspecified. Sort keys or results when pagination, output, or a test requires stable order. | `sort.Strings(keys)` |
| Text | Range over a string for decoded runes and byte offsets. Index it for bytes. Check what unit the API promises. | `for offset, r := range text` |
| Allocation | Preallocate when a credible size is known. Keep capacity separate from length when appending. | `out := make([]Item, 0, len(input))` |
| Filtering | Allocate a fresh result when input must survive the operation. In-place filtering through a shared slice can change a retry's data. | Use `out = append(out, row)` on a new slice. |

## 8. Suppression policy

| Rule | Convention | Example |
| --- | --- | --- |
| Baseline | Keep the repository's vet, lint, test, and race checks intact. Fix the cause before adding an exception. | Correct a copied mutex by changing ownership. |
| Scope | Follow the actual linter's syntax. Target a single diagnostic on one declaration or line and include the reason. | `//nolint:revive // Name matches the published API.` for a project using golangci-lint. |
| Unused results | Handle errors that can change the outcome. If an API guarantees that an error can safely be ignored, explain why at the call site. | `bytes.Buffer.Write` always returns a nil error. |
| Generated files | Fix the generator or its inputs. Keep project-wide exclusions limited to the intended generated paths. | Regenerate a protocol binding from its schema. |
| Build constraints | Check the affected target before calling code unreachable. Keep build tags meaningful. | Verify a platform implementation alongside its fallback. |
| Unsafe operations | Prefer ordinary Go. Justify a necessary use of `unsafe` and document bounds, alignment, pointer lifetime, and ownership at the operation. | Benchmark the safe implementation before claiming a performance advantage. |

## 9. Function design

| Rule | Convention |
| --- | --- |
| Length | Aim for 40–50 lines or fewer. For longer functions, split independent decisions or explain which steps must stay together. |
| Parameters | Aim for at most five parameters, excluding the receiver and conventional context. Preserve required interface signatures. Group related options when a caller needs to choose among them. |
| Nesting | Target three levels and stay within four absent a concrete constraint. Flatten with early returns and `continue`. Count nested decisions separately from sibling switch cases. |
| Guards | Check preconditions before acquiring resources or starting goroutines. Keep ordinary execution easy to trace. |
| Context | Pass `ctx context.Context` first to operations that use it. Forward a caller's context. Get it from `r.Context()` in an HTTP handler. Keep request contexts out of long-lived structs. |
| Results | Put `error` last. Use named results for ambiguous pairs or when deferred cleanup needs to affect the returned error. Prefer explicit returns in nontrivial bodies. |
| Configuration | Use a small options struct with useful zero values for related settings. Add functional options only when actual construction patterns justify the extra API. |
| Ownership | State whether the operation alters the input or keeps a reference after returning. Preserve caller data for retries unless consumption is part of the API. |
| Dependencies | Accept a function for one operation or a small interface for a genuine capability. Avoid adding a wrapper around a generated client solely for mocking. |

This function returns a new slice. The caller can retry with the original input, including its blank entries.

```go
func nonBlank(labels []string) []string {
	out := make([]string, 0, len(labels))
	for _, label := range labels {
		if strings.TrimSpace(label) == "" {
			continue
		}
		out = append(out, label)
	}
	return out
}
```

## 10. Error handling

| Situation | Convention | Example |
| --- | --- | --- |
| Failure | Return an error for recoverable failures. Treat other returned values as unspecified on failure unless the API documents partial success. | Handle bytes returned by `Read` before processing its error. |
| Messages | Use short lowercase descriptions without terminal punctuation. Include the operation and safe identifying context. | `errors.New("invalid search limit")` |
| Wrapping | Use `%w` when callers should be able to inspect the cause. Usually put it last. A sentinel can go first to highlight the category. Exposing a dependency error can become part of the public API. | `fmt.Errorf("load catalog: %w", err)` |
| Matching | Use `errors.Is` for a known condition and `errors.As` to inspect a typed error through wrappers. | `errors.Is(err, context.Canceled)` |
| Sentinels | Provide a stable sentinel or error type when a caller needs to branch. Avoid parsing error strings. | `ErrInvalidLimit` |
| Recovery | Match only the failure that permits a fallback. Propagate other errors with useful context. | A missing optional file may use defaults. A permission failure should surface. |
| Cleanup | Check flush and close errors when writing. Preserve the primary error if cleanup also fails. | Use `errors.Join` when both failures matter and the module supports it. |
| Panics | Use ordinary errors for invalid input. Reserve panic for broken invariants. Limit `Must...` helpers to cases such as fixed program data. | `regexp.MustCompile` for a constant pattern. |

The examples in sections 10, 19, and 21 share a package. A query parameter is optional. Only omission receives the default. Empty, repeated, malformed, and out-of-range values all fail before the service runs.

```go
const (
	defaultLimit = 10
	maxLimit     = 50
)

// ErrInvalidLimit signals a supplied search limit that is invalid or repeated.
var ErrInvalidLimit = errors.New("invalid search limit")

func parseLimit(values []string) (int, error) {
	if len(values) == 0 {
		return defaultLimit, nil
	}
	if len(values) != 1 {
		return 0, ErrInvalidLimit
	}
	n, err := strconv.Atoi(values[0])
	if err != nil || n < 1 || n > maxLimit {
		return 0, ErrInvalidLimit
	}
	return n, nil
}
```

## 11. Logging

Use the project's existing logger. Let the executable choose the handler, destination, and level. The examples use [`log/slog`](https://pkg.go.dev/log/slog) for projects on Go 1.21 or later. A project using `log` can keep its existing `Printf` conventions.

| Level | Use | Example |
| --- | --- | --- |
| Debug | Internal decisions, counts, or diagnostic timing. | `logger.DebugContext(ctx, "filtered candidates", "count", count)` |
| Info | A significant outcome a maintainer may want to confirm. | `logger.InfoContext(ctx, "search completed", "results", len(rows))` |
| Warn | An unexpected condition that the application handled. | `logger.WarnContext(ctx, "serving cached results", "attempt", attempt)` |
| Error | An operation failed and needs attention. | `logger.ErrorContext(ctx, "catalog unavailable", "code", code)` |

| Rule | Convention | Example |
| --- | --- | --- |
| Component | Give the component a stable name. Add approved request fields close to their source. | `logger.With("component", "catalog")` |
| Fields | Use stable keys, useful value types, and a consistent unit. Check key-value pairs with vet. | `slog.Duration("elapsed", elapsed)` |
| Context | Pass the request context to context-aware methods. Check how the configured handler extracts trace IDs. | `logger.InfoContext(ctx, "cache refreshed")` |
| Errors | Preserve the error chain through helpers. Log once where the operation is handled, retried, or abandoned. Check the error text for sensitive values first. | `logger.ErrorContext(ctx, "refresh failed", "err", safeErr)` |
| Volume | Record a decision or a batch summary. Keep per-item events bounded and diagnostic. | `log.Printf("imported %d rows, skipped %d", accepted, skipped)` |
| Sensitive data | Exclude credentials, tokens, personal data, and raw payloads at every level. Prefer an allowlist of safe fields. | Record `payload_bytes` and an approved request ID. |
| Cost | Arguments are evaluated before the log call. Gate costly summaries or defer their construction with `slog.LogValuer`. | `logger.Enabled(ctx, slog.LevelDebug)` |
| Output | Keep machine-readable command output separate from diagnostics. Let the entry point decide when to exit. | A JSON export writes data to stdout and logs to stderr. |

A failed request rarely warrants terminating the process. The standard `log.Fatal` calls `os.Exit`, which skips deferred cleanup. Return the error through the layers that own resources before deciding the exit code in `main`.

## 12. Documentation

Write for maintainers and agents who need to call the code without reconstructing the implementation. Use [Go doc comments](https://go.dev/doc/comment) for public contracts and ordinary comments near decisions that need explanation.

| Item | What to document |
| --- | --- |
| Packages | Give each package a clear purpose above its `package` clause. Use `doc.go` for a substantial overview when that fits the repository. |
| Exports | Begin a declaration's doc comment with its name. Explain the behavior or guarantee the name alone leaves out. Cover exported constants, variables, and fields that carry a contract. |
| Types | Explain construction, the zero value, copy restrictions, and whether concurrent use is safe. |
| Interfaces | Document what implementers must do, including ownership, errors, and when callbacks can run. Explain extra constraints on concrete implementations. |
| Functions and methods | State units, defaults, mutations, meaningful result combinations, and errors the caller may handle. Document cancellation and resource ownership where they matter. |
| Internal helpers | Keep a useful one-liner for a non-obvious decision or invariant. Avoid paraphrasing the signature. |
| Accessors | Tell callers if the returned data is shared or copied, whether the method blocks, and whether the caller must close anything. |
| Tests | Let a descriptive test name state the scenario and outcome. Explain unusual fixtures, timing constraints, or reproductions next to the setup. |
| Examples | Use `Example...` functions in test files for reusable public APIs. Add an output comment for deterministic output that `go test` should verify. |
| Deprecations | Start a separate paragraph with `Deprecated:` and give a replacement or migration path. |
| Placement | Put doc comments directly above the declaration. Write complete sentences. Use ordinary comments for implementation decisions. |
| Follow-ups | Follow the project's TODO format. Include the issue or owner and a clear removal condition. |

### Substantive module overviews

In Go, the package is usually the unit readers discover through documentation. Describe what it produces, why it exists, the normal caller and entry point, assumptions it relies on, and where responsibility passes to another component. Reserve module-wide setup and deployment details for the project's documentation.

```go
// Package search applies a shared limit policy to catalog searches.
//
// HTTP handlers and batch jobs pass decoded limit values to Search before
// contacting the catalog. Only an omitted limit receives the default.
// Callers preserve repeated values so Search can reject ambiguous input.
//
// The caller supplies the catalog operation and owns response formatting.
// This package does not choose HTTP status codes or retry failed requests.
package search
```

## 13. Code formatting

| Rule | Convention |
| --- | --- |
| Formatter | Use `gofmt` and the repository's configured import tooling. Run `gofmt -l` on changed Go files for a read-only check. Inspect its output because listed files need formatting. |
| Line length | Go has no fixed column limit. Give complex arguments or conditions a meaningful name before wrapping a call. Keep short signatures, conditionals, and URLs readable. |
| Literals | Use field names when positions could be confused. Keep the closing brace aligned and let gofmt manage indentation. Use trailing commas for multiline literals. |
| Zero values | Omit zero-valued fields in keyed literals unless the explicit zero is significant to the reader. |
| Scope | Review formatter output. Avoid unrelated file rewrites, changes to generated files, or new development dependencies for a local style preference. |

## 14. File layout, imports, and exports

| Rule | Convention | Example |
| --- | --- | --- |
| Package scope | Group code by the capability callers use. Split packages when responsibilities or dependencies justify separate APIs. | Put query policy in `search` and transport details in the existing adapter. |
| Visibility | Start with unexported declarations. Use `internal` for packages that belong to a limited import tree. | `internal/catalog` |
| Imports | Group standard library, other dependencies, generated protocol bindings, and side-effect imports in that order where supported. Follow the repository's automatic grouping. | `"context"` and `"errors"` in the standard group. |
| Aliases | Keep the ordinary package name unless resolving a conflict or clarifying generated code. Use lowercase aliases consistently. | `catalogpb "example.org/api/catalog/v1"` |
| Dot imports | Keep the package qualifier visible so readers can find the declaration. | `errors.Is(err, target)` |
| Blank imports | Confine registration side effects to the executable or tests that need them. Explain what depends on registration. | `_ "image/jpeg"` registers the JPEG decoder. |
| Dependencies | Prevent import cycles by locating a narrow contract with its consumer. Check whether a caller actually needs a new package. | A handler accepts a lookup function without importing the concrete store. |
| Generated sources | Maintain schemas and generators at their source. Confirm the command and review the generated diff. | Follow the project's documented `go generate` target. |

## 15. Entry points and startup side effects

| Rule | Convention | Example |
| --- | --- | --- |
| Executables | Keep flag parsing, logger setup, dependency creation, and exit decisions near `main`. | `run(ctx, args, stdout)` can return an error to `main`. |
| Import safety | Keep `init` and package initializers free of network calls, background workers, and environment-dependent failure. | Construct a client in `run` after validating settings. |
| Flags | Let an executable own its command-line surface. Pass the resulting settings to reusable packages. | Use a separate `flag.FlagSet` for a tested subcommand. |
| Process context | Derive the root lifetime at the entry point and release signal resources. | `ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt)` followed by `defer stop()`. |
| Shutdown | Stop intake, signal workers, wait for owned goroutines, and release dependencies in the right order. | Use a bounded shutdown context that remains live after the request context ends. |

## 16. Properties and accessors

| Operation | Convention | Example |
| --- | --- | --- |
| Read | Prefer a field when unrestricted access preserves the contract. Name a simple getter after the property. | `u.Name()`, `cfg.Timeout` |
| Update | Use a method when mutation must preserve an invariant. Return an error if callers can supply an invalid value. | `SetLimit(n int) error` |
| Compute | Make a derived value easy to identify. Avoid a second mutable copy of a value that can cheaply be computed. | `Remaining() time.Duration` |
| Snapshot | Protect mutable internals. State whether a returned slice, map, or pointer may be retained and changed. | `slices.Clone(c.ids)` for a slice of value IDs. |
| I/O | Signal remote work through the operation name, context, and error result. | `FetchProfile(ctx, id)` |

A pointer receiver lets the method modify the receiver's fields. A value receiver can still modify backing storage through a slice or map. Review both the receiver and the fields before promising an independent copy.

## 17. Shared state and services

| Rule | Convention |
| --- | --- |
| Default state flow | Pass dependencies explicitly. Keep process-wide state small and identify which component can replace or close it. |
| Ownership | Give each mutable value one owner or a clear synchronization policy. Protect the whole decision that must be atomic, including reads used to compute a write. |
| Synchronization | A mutex often fits shared state. A channel can express a handoff. Choose the simplest mechanism that enforces the contract. |
| Copying | Avoid copying locks and other synchronization primitives after use, including through range variables, struct copies, and value receivers. |
| Critical sections | Keep blocking calls, callbacks, and logging outside the lock when possible. Check lock ordering for operations involving two owners. |
| Service lifetime | Reuse clients designed for concurrent use. Define who starts, cancels, waits for, and closes each service. |
| Testing | Give tests fresh state. Avoid changing process globals to intercept a dependency, especially when tests run in parallel. |

Here each snapshot owns its slice. Copying the slice header alone would leave the caller sharing memory with future updates.

```go
type recentIDs struct {
	mu  sync.Mutex
	ids []int
}

func (r *recentIDs) snapshot() []int {
	r.mu.Lock()
	defer r.mu.Unlock()
	return slices.Clone(r.ids)
}
```

## 18. Models, schemas, and runtime validation

| Rule | Convention | Example |
| --- | --- | --- |
| External shape | Give wire fields explicit names and types. Decode into a fresh value so omitted fields cannot inherit a prior request's values. | `Limit *int` with a `json:"limit"` tag. |
| Presence | Decide whether zero, omission, and explicit null differ. A pointer alone can collapse missing and null on a fresh decode. | Use a field with explicit presence tracking if null must be rejected separately. |
| Unknown fields | Follow the protocol's compatibility policy. For a closed JSON schema use a decoder configured to reject unknown fields. | `dec.DisallowUnknownFields()` |
| Complete input | For endpoints accepting one JSON value, check for trailing data. Keep body limits and content handling in the transport. | A second decode should return `io.EOF`. |
| Validation | Separate wire decoding from business rules and validate relationships across fields before starting work. | Parse a limit before enforcing `1 <= n && n <= maxLimit`. |
| Output | Test exact wire shapes when callers depend on them. Check tags, omission, and nil collections with the project's encoder. | With standard `encoding/json`, a nil slice normally encodes as `null` and an empty slice as `[]`. |
| Compatibility | Reuse generated models for established protocols. Map to a domain type when the transport permits states the application cannot handle. | Keep unknown event versions out of a handler for a known version. |

For a closed request using [`encoding/json`](https://pkg.go.dev/encoding/json), the transport can reject a second JSON value even when the first one was valid. This example requires an object and deliberately treats a null limit like an omitted one.

```go
type searchRequest struct {
	Limit *int `json:"limit"`
}

func decodeRequest(r io.Reader) (searchRequest, error) {
	dec := json.NewDecoder(r)
	dec.DisallowUnknownFields()
	var req *searchRequest
	if err := dec.Decode(&req); err != nil {
		return searchRequest{}, err
	}
	if req == nil {
		return searchRequest{}, errors.New("expected a search object")
	}
	if err := dec.Decode(new(json.RawMessage)); err != io.EOF {
		return searchRequest{}, errors.New("expected a single JSON value")
	}
	return *req, nil
}
```

## 19. Testing

Use the standard [`testing` package](https://pkg.go.dev/testing) and the project's existing test tools. Keep setup, the operation, and the observable result easy to find.

| Rule | Convention | Example |
| --- | --- | --- |
| Location | Use `_test.go` files. Choose an external test package for a caller's view or the same package for necessary internal checks. | `package search_test` exercises the exported API. |
| Names | Name the behavior and give subtests distinct, searchable scenarios. | `TestSearchLimit/repeated` |
| Cases | Use a table when inputs and expected results vary but the exercise stays the same. Split cases that require different setup or assertions. | Check omission, both endpoints, and the first value outside each bound. |
| Failures | Show the operation, relevant inputs, actual result, and expected result. Continue independent checks with `t.Errorf`. Stop with `t.Fatalf` if proceeding would be unsafe. | `t.Errorf("Count(%q) = %d, want %d", key, got, want)` |
| Equality | Compare observable fields directly. For complex data, follow the project's diff convention and label the direction. | `cmp.Diff(want, got)` gives `-want +got` in projects using go-cmp. |
| Errors | Check meaningful categories and effects. Compare exact wording only when the text itself is contractual. | A rejected request returns `ErrInvalidLimit` and makes zero lookups. |
| Helpers | Use `t.Helper()` for test helpers that report failures. Keep the behavior under test visible in each case. | A fixture builder can create a store and register `t.Cleanup`. |
| Isolation | Prefer real local behavior and small fakes at external boundaries. Give each case its own mutable state and cleanup. | Use `httptest.NewServer` to check actual request encoding. |
| Parallelism | Use `t.Parallel()` only for independent tests. Avoid process-wide changes in parallel tests or their descendants. | `t.Setenv` requires a sequential test with no parallel ancestor. |
| Workers | Report worker results to the test goroutine. Only that goroutine may call `t.Fatal` or `t.FailNow`. | Return an error through a channel and wait for the worker before finishing. |
| Regression coverage | Reproduce the failure through the affected caller. For parsers, consider fuzz seeds for unusual inputs and assert invariants. | A successfully parsed limit always falls in the supported range. |

The examples omit imports. This test exercises `Search` from section 21 with the parser from section 10. It checks the value the catalog actually receives. [`t.Context()`](https://pkg.go.dev/testing#T.Context) requires Go 1.24 or later. For older projects, use a test-owned context and cancel it during cleanup.

```go
func TestSearchLimit(t *testing.T) {
	tests := []struct {
		name      string
		values    []string
		wantLimit int
		wantErr   error
	}{
		{name: "omitted", wantLimit: 10},
		{name: "minimum", values: []string{"1"}, wantLimit: 1},
		{name: "maximum", values: []string{"50"}, wantLimit: 50},
		{name: "empty", values: []string{""}, wantErr: ErrInvalidLimit},
		{name: "repeated", values: []string{"2", "3"}, wantErr: ErrInvalidLimit},
		{name: "malformed", values: []string{"two"}, wantErr: ErrInvalidLimit},
		{name: "below", values: []string{"0"}, wantErr: ErrInvalidLimit},
		{name: "above", values: []string{"51"}, wantErr: ErrInvalidLimit},
	}
	for _, tc := range tests {
		t.Run(tc.name, func(t *testing.T) {
			calls := 0
			lookup := func(_ context.Context, limit int) ([]string, error) {
				calls++
				if limit != tc.wantLimit {
					t.Errorf("lookup limit = %d, want %d", limit, tc.wantLimit)
				}
				return nil, nil
			}

			_, err := Search(t.Context(), tc.values, lookup)

			if !errors.Is(err, tc.wantErr) {
				t.Errorf("Search(%q) error = %v, want %v", tc.values, err, tc.wantErr)
			}
			wantCalls := 1
			if tc.wantErr != nil {
				wantCalls = 0
			}
			if calls != wantCalls {
				t.Errorf("lookup calls = %d, want %d", calls, wantCalls)
			}
		})
	}
}
```

## 20. Async patterns

| Rule | Convention |
| --- | --- |
| Synchronous APIs | Prefer a synchronous operation when the caller can decide whether to start a goroutine. Document any work that outlives the call. |
| Context | Pass `ctx context.Context` first and forward it through the call chain. Use the standard interface. Avoid custom context types, nil contexts, storing request contexts in structs, or passing ordinary options as context values. |
| Channel direction | Express the permitted operation in the signature. A producer can accept `chan<- int` and a consumer can accept `<-chan int`. |
| Deadlines | Respect the caller's deadline. Call the cancel function for a derived context as soon as its work finishes, even on success. |
| Ownership | Give every goroutine a clear exit path and an owner that waits for it. Decide how failures reach the owner and whether siblings should stop. |
| Channels | Let the sender responsible for the final send close the channel when receivers need a completion signal. Coordinate multiple senders before closing. |
| Backpressure | Bound concurrency and queue size. Give a blocked send or receive a way to stop if the other side leaves. |
| Synchronization | Protect shared state consistently. Keep locks away from blocking sends, slow I/O, and callbacks that might acquire the same lock. |
| Retries | Cancellation can arrive after a write has taken effect. Check whether a retry could duplicate work and use the project's deduplication mechanism. |
| Tests | Coordinate with explicit signals. Bound waits so a regression fails promptly. A sleep cannot prove another goroutine has reached a particular line. |

A consumer might leave before the next ID is ready. This helper lets the producer stop even if nobody is receiving. If both cases are ready, `select` can choose either one. A stronger delivery guarantee needs an explicit protocol.

```go
func sendID(ctx context.Context, out chan<- int, id int) error {
	select {
	case out <- id:
		return nil
	case <-ctx.Done():
		return ctx.Err()
	}
}
```

The unbuffered channel has no receiver, so sending cannot succeed. The buffered result channel lets the worker report completion even if the test times out.

```go
func TestSendIDStopsWithoutReceiver(t *testing.T) {
	ctx, cancel := context.WithCancel(t.Context())
	defer cancel()
	out := make(chan int)
	done := make(chan error, 1)

	go func() { done <- sendID(ctx, out, 7) }()
	cancel()

	select {
	case err := <-done:
		if !errors.Is(err, context.Canceled) {
			t.Errorf("sendID error = %v, want context.Canceled", err)
		}
	case <-time.After(time.Second):
		t.Fatal("sendID did not stop after cancellation")
	}
}
```

## 21. API boundaries

| Rule | Convention |
| --- | --- |
| Ingress | Reject malformed input before applying defaults. When query parsing errors matter, use `url.ParseQuery(r.URL.RawQuery)` and check the error. `r.URL.Query()` silently discards malformed pairs. |
| Presence | Preserve repeated values and distinguish omission from an empty value. Use `query["limit"]` when `query.Get("limit")` would lose information. |
| Domain policy | Validate once at the shared boundary. Pass a checked value to the operation. Keep transport-specific details out of the service. |
| Dependencies | Accept only the capability the caller needs. A function works for a single operation. Use a small consumer-owned interface for related methods. |
| Failures | Map errors to stable public responses at the boundary. Keep cancellation, invalid input, and dependency failures distinct. Avoid exposing raw error text. |
| HTTP | Pass `r.Context()` downstream. Set headers and status before writing the body. Handle write failures without attempting a second response. |
| Middleware | Keep tracing, authentication, and other shared policies in the project's middleware. Keep endpoint-specific validation with the operation. |
| Events and messages | Check the event version and payload before dispatch. Let the messaging adapter own acknowledgement, redelivery, and duplicate handling. |

This example uses the parser in section 10. The caller supplies a synchronous catalog operation. An invalid limit or an already canceled request prevents the lookup. The operation receives the same context so it can observe later cancellation.

```go
// Search validates a limit from 1 to 50, defaulting to 10 when values is empty.
// Invalid or repeated values return ErrInvalidLimit. If ctx is already done
// after validation, Search returns ctx.Err() without calling lookup.
// Otherwise Search calls lookup once and returns its results and error.
// The caller must supply a non-nil lookup function.
func Search(ctx context.Context, values []string, lookup func(context.Context, int) ([]string, error)) ([]string, error) {
	limit, err := parseLimit(values)
	if err != nil {
		return nil, err
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	return lookup(ctx, limit)
}
```

## 22. Final check

1. Confirm the module, supported Go version, build constraints, platforms, and generated code boundaries. Check that the change works with the project's declared versions.
2. Check names, scope, function size, parameters, nesting, receivers, interfaces, and the cost of copying or sharing values.
3. Check zero values, typed nils, omitted fields, error wrapping, cleanup, and panic behavior. Verify that logs are useful, safe, and emitted at the right level.
4. Review package documentation, exported contracts, visibility, import groups, formatting, and the rationale for any lint exceptions.
5. Identify who owns each resource, slice, map, channel, and goroutine. Exercise cancellation, early exits, and retries when they affect the change.
6. Trace valid and invalid input through the affected caller. Check wire compatibility, service failures, and whether rejected requests can cause side effects.
7. For implementation work, run the project's quality command and any checks it leaves uncovered. Inspect `gofmt -l` output for changed Go files. Run `go vet ./...` and `go test ./...` from each affected module as appropriate. For concurrent changes, run `go test -race ./...` where supported.
8. Report verification gaps, including untested build tags or platforms. During a read-only review, distinguish observed results from recommended checks.
