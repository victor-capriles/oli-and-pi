---
name: api-design
description: "Use when designing, implementing, testing, or reviewing an HTTP API contract, including changes to response defaults, pagination, errors, permissions, or retry behavior. Skip internal refactors that leave the HTTP contract unchanged."
---

# API Design Standards

## Goal

Design HTTP APIs that callers can predict, integrate with, recover from, and keep using as the service evolves. Apply only the sections relevant to the current change. Avoid complexity for hypothetical future requirements.

## Repository-specific guidance

Read `AGENTS.md`, the published contract or OpenAPI description, nearby handlers, middleware, tests, and at least one affected client when available. Check which versions are supported, how the project authenticates callers, and where it defines validation, error responses, and compatibility guarantees.

Respect existing API contracts and project conventions, but evaluate them critically. When a convention conflicts with established practice, explain the problem, show a concrete impact on consumers, recommend an alternative, and offer to refactor it. Explain compatibility and migration costs. Obtain explicit approval before expanding the scope. Continue independent work within the agreed scope. In a read-only review, report the finding without editing files.

For example, a legacy endpoint returns `200` for rejected orders. Clients that check only the status can show a false confirmation. Offer to migrate to a documented `400` or `422` response after checking how existing clients handle non-success responses. Keep unrelated endpoints unchanged. A different naming preference alone is a weak reason to migrate.

## 1. Shared engineering guidance

Follow one caller from request to observable result. Use [boundary discipline](../engineering-principles/references/boundary-discipline.md) for parsing and validation. Apply the project's language skill to the implementation. Keep HTTP decisions here.

| Task | Focus | Evidence to look for |
| --- | --- | --- |
| Design | What does the caller need to accomplish and how will it recover? | A concrete request, response, and likely failure |
| Implementation | Which existing behavior must survive? | A client that relies on a default, status, field, or side effect |
| Review | What changes for a caller, even if the route and schema look identical? | A reproducible input, the before-and-after outcome, and a focused correction |

Use HTTP semantics for protocol rules. The fictional order service below illustrates one coherent contract. Its names, limits, and policies are local choices.

## 2. Resource-oriented design

Start with the business outcome. Identify what has a stable identity, who owns it, and which state transitions are permitted.

| Caller need | Design | Example |
| --- | --- | --- |
| Follow a purchase over time | Give the order a durable address. | `GET /orders/ord_42` |
| Read items belonging to one order | Nest a collection when the parent determines scope or identity. | `GET /orders/ord_42/items` |
| Change a note | Expose the specific writable field. | `PATCH /orders/ord_42` |
| Cancel an open order | Let the server check current state and authorization before the transition. | `POST /orders/ord_42/cancel` |
| Track a separately approved cancellation | Model the request as a resource if clients need its own identity and lifecycle. | `POST /orders/ord_42/cancellations` |

Choose one cancellation model for the actual requirement. For the remaining examples, cancellation is an action. A canceled order remains available for lookup.

## 3. Naming conventions

| Rule | Prefer | Avoid |
| --- | --- | --- |
| Use plural nouns for ordinary collections. | `GET /orders` | `GET /getAllOrders` |
| Give an item a stable address. | `GET /orders/ord_42` | `GET /getOrderById?id=ord_42` |
| Let the HTTP method express ordinary creation. | `POST /orders` | `POST /createOrder` |
| Name a genuine business transition. | `POST /orders/ord_42/cancel` | `GET /cancelOrder/ord_42` |
| Expose only meaningful ancestry. | `/orders/ord_42/items` | Requiring the entire organization hierarchy for a globally addressable order |
| Match the project's field casing and vocabulary. | `created_at` and `updated_at` | `created_at` and `updatedAt` in one representation |

Keep identifiers opaque to consumers. Avoid encoding business decisions in ID prefixes or lengths. For custom business actions, use a verb as the final path segment. Reserve custom actions for operations that cannot be naturally expressed through standard HTTP methods.

## 4. HTTP methods

| Method | Intended use | Repeat behavior |
| --- | --- | --- |
| `GET`, `HEAD` | Retrieve a representation or its headers. Keep business mutations off safe methods. | Following a link, prefetching, or retrying must be safe. |
| `POST` | Create a server-identified resource or submit an operation. | Check for an explicit replay guarantee before retrying. |
| `PUT` | Create or replace the state at a known address. Document omitted fields. | Repeating the same request has the same intended effect. |
| `PATCH` | Apply a defined set of changes atomically. Specify the patch format. | Setting a note can be idempotent. Appending an item twice can create duplicates. |
| `DELETE` | Remove the association between a resource and its address. | Repetition is idempotent even if the first response is `204` and the next is `404`. |

Before proposing a method change, compare the endpoint's behavior with the method semantics in RFC 9110 and the PATCH rules in RFC 5789. Check how existing clients use the endpoint.

## 5. HTTP status codes

Choose the status for the HTTP operation. A successful lookup of a canceled order returns `200` with the order's current state. Rejecting an attempt to cancel a shipped order can return `409`.

| Status | Meaning | Example or required behavior |
| --- | --- | --- |
| `200 OK` | Completed with a representation | Return the selected order or an empty collection. |
| `201 Created` | A resource now exists | After creation via POST, return `Location: /orders/ord_42`. |
| `202 Accepted` | Accepted for processing, outcome pending | Tell the caller how to check progress. |
| `204 No Content` | Completed without response content | Send no JSON body. |
| `400 Bad Request` | Invalid request | Malformed JSON or invalid query syntax. |
| `401 Unauthorized` | Missing or invalid authentication | Include an applicable `WWW-Authenticate` challenge. |
| `403 Forbidden` | Request refused | The caller lacks the right to cancel the order. |
| `404 Not Found` | Resource unavailable or existence concealed | Apply a consistent disclosure policy. |
| `405 Method Not Allowed` | This resource does not support the method | Include the supported methods in `Allow`. |
| `409 Conflict` | Current state conflicts with the operation | The order has already shipped. |
| `412 Precondition Failed` | A supplied precondition failed | The caller edited a stale order version. |
| `413 Content Too Large` | Request exceeds the accepted size | Reject an oversized bulk request. |
| `415 Unsupported Media Type` | Unsupported representation | The endpoint requires a different patch format. |
| `422 Unprocessable Content` | Valid syntax, unacceptable instructions | The quantity is outside the permitted range. Some APIs use `400` for validation. |
| `429 Too Many Requests` | Request limit reached | Explain the limit and supply `Retry-After` when useful. |
| `500 Internal Server Error` | Unexpected server failure | Provide a safe support identifier. The write outcome may be unknown. |
| `502`, `503`, `504` | Invalid upstream response, unavailable service, or gateway timeout respectively | Check whether retrying the operation is safe. |

Use RFC 9110 and RFC 6585 to resolve ambiguity about status codes.

## 6. Request design

| Component | Convention | Example |
| --- | --- | --- |
| Path | Identify the target. | `/orders/ord_42` |
| Query | Express filters, sorting, or a bounded view. Keep secrets out of URLs. | `?status=open&limit=2` |
| Headers | Carry authentication, representation preferences, and request controls. | `Content-Type`, `If-Match`, `Idempotency-Key` |
| Body | Accept only client-writable input for this operation. Document required fields, defaults, and allowed combinations. | Accept product and quantity. Derive price and owner on the server. |
| Media type | Document accepted encodings for each operation. Preserve the encodings existing clients rely on. | This service accepts `application/json` for order creation and `application/merge-patch+json` for note updates. |

The examples omit credentials and transport framing. This order belongs to the authenticated customer. The client creates a key once for this purchase and retains it across attempts.

```http
POST /orders HTTP/1.1
Host: api.example.com
Content-Type: application/json
Idempotency-Key: "a7fd7e10-5906-4102-b748-905ed474c131"

{"product_id":"prod_8","quantity":2}
```

## 7. Response design

Return enough information for the caller's next decision. Keep identifiers and field meanings consistent across create, read, and list responses. Declare any differences between a summary and a complete representation.

```http
HTTP/1.1 201 Created
Location: /orders/ord_42
Content-Type: application/json
Request-Id: req_803

{
  "id": "ord_42",
  "status": "open",
  "product_id": "prod_8",
  "quantity": 2,
  "total": {"amount_minor": 2500, "currency": "USD"},
  "created_at": "2026-12-20T09:00:00Z"
}
```

| Decision | Check |
| --- | --- |
| Shape | Reuse the project's envelopes. For new collections, leave room for continuation information. Define the empty result. |
| Related data | Use a reference when related objects are large. Bound and authorize any optional expansion. |
| Projection | Document omitted fields, fields returned as null, and fields that require a separate permission. Keep internal models private. |
| Next action | When progress depends on the caller, return a documented state and the action or link needed to proceed. |

## 8. Data representation

| Value | Convention | Example |
| --- | --- | --- |
| Identifiers | Preserve the exact value across languages. Check [JSON number precision](https://www.rfc-editor.org/rfc/rfc8259.html#section-6) for large integers. | `"ord_42"` |
| Money | Specify currency, scale, rounding, and exact representation. Verify the unit for each supported currency and operation. | In minor units, `2500` means 25 USD or 2,500 JPY. |
| Time | Distinguish instants, calendar dates, and durations. Use [RFC 3339](https://www.rfc-editor.org/rfc/rfc3339.html) for instants where practical. | `created_at` includes an offset. `expires_in_seconds` declares a unit. |
| Absence | Define omission, null, empty strings, zero, and false separately where they change behavior. | Omitting `notify` keeps the preference. `false` disables it. |
| States | Define legal transitions and terminal outcomes. Provide safe handling for unfamiliar values. | An unfamiliar order status should not trigger fulfillment. |
| Collections | Document ordering, duplicates, and whether an update replaces, clears, or appends. | An empty list can intentionally clear a selection. |

For a partial update, [JSON Merge Patch](https://www.rfc-editor.org/rfc/rfc7396.html) uses null to remove an object member and replaces arrays as a whole. [JSON Patch](https://www.rfc-editor.org/rfc/rfc6902.html) specifies operations such as add, replace, and remove. Choose a format that can express the caller's intent.

## 9. Input validation

| Check | Order example |
| --- | --- |
| Parse the wire representation first. | Reject invalid JSON and malformed query values before applying defaults. |
| Validate structure and ownership of fields. | Require `product_id` and an integer `quantity`. Prevent callers from setting `total` or `status`. |
| Distinguish omission from invalid input. | Default only an omitted `limit`. In this API, `?limit=` and `?limit=2&limit=3` are invalid. |
| Check business rules before committing effects. | Accept quantities from 1 to 20. Check inventory and reserve it consistently under contention. |
| Follow the compatibility policy for unknown fields. | Reject unsupported writes where required. Keep readers tolerant of documented additive response fields. |

Test the minimum, maximum, first invalid values, and any ambiguous combinations. Verify rejected orders leave no reservation, payment, or fulfillment event behind.

## 10. Error handling

An error should tell the caller what failed, what it can do next, and how to identify this occurrence. Follow an established error contract. For a new HTTP API, consider RFC 9457 Problem Details.

Avoid an ambiguous response such as `200 OK` with `{"error":"Something went wrong"}` when creation was rejected. For a new purchase with its own key and `quantity` set to 0, the order service returns the following error.

```http
HTTP/1.1 422 Unprocessable Content
Content-Type: application/problem+json
Request-Id: req_804

{
  "type": "https://api.example.com/problems/invalid-quantity",
  "title": "Invalid order quantity",
  "status": 422,
  "detail": "Choose a quantity between 1 and 20.",
  "instance": "urn:example:request:804",
  "errors": [
    {"pointer": "#/quantity", "code": "out_of_range", "min": 1, "max": 20}
  ]
}
```

| Audience | What to provide |
| --- | --- |
| Software | Use the resolved `type` URI as the primary problem identifier. Document extensions such as `errors` and stable field codes. Clients should ignore unknown extensions and avoid parsing prose. |
| Developer | Keep `title` stable for the problem category. Describe the correction in `detail`. Match the body `status` to the HTTP status when supplied. |
| Support | Identify the occurrence using `instance` or a diagnostic ID. Keep secrets, stack traces, and raw dependency errors private. |

Where available, a category, code, parameter, documentation link, and request log help the developer diagnose a failure. Preserve those distinctions when translating upstream errors to your own public model.

## 11. Pagination

Design pagination before an unbounded collection grows. Adding a default limit later can silently truncate results for existing consumers. A small, permanently bounded set may need no pagination.

| Need | Suitable approach | Trade-off |
| --- | --- | --- |
| Browse a large, changing order feed | Cursor over a stable, indexed sort | Requires a deterministic position and continuation rules. |
| Jump to page 37 of a small admin table | Page number or offset with a fixed order | Inserts or deletions before the position can repeat or skip rows. Deep offsets can be costly. |
| Export precisely the orders visible at one instant | Snapshot or export job | Define snapshot lifetime, resource cost, and recovery after expiry. |

For `GET /orders?status=open&limit=2` the service sorts by `created_at DESC, id DESC`. The unique ID breaks ties. Both records below would share a timestamp-only cursor.

```json
{
  "data": [
    {"id": "ord_42", "status": "open", "created_at": "2026-12-20T09:00:00Z"},
    {"id": "ord_41", "status": "open", "created_at": "2026-12-20T09:00:00Z"}
  ],
  "next_cursor": "cur_P8zZ"
}
```

The next request is `GET /orders?status=open&limit=2&cursor=cur_P8zZ`. Continue strictly after the last returned pair. This service defaults to 20, accepts 1 through 100, and returns `"next_cursor": null` at the end.

- Keep cursors opaque. Bind them to the relevant scope, filters, and sort. Check permissions on each request. A cursor grants no access.
- Define invalid and expired cursor behavior. Do not silently restart on page one. Test deletion of the previous page's last record.
- Describe changes during traversal. A live list can lose orders that leave the filter. A stable sort alone cannot freeze membership.
- Follow the explicit end signal. A short or even empty page can still have a continuation. Treat link-based and token-based interfaces as distinct contracts.

## 12. Filtering, sorting, and searching

| Decision | Check | Example |
| --- | --- | --- |
| Filters | Document supported fields, operators, how conditions combine, and behavior for unknown filters. | An unsupported `status` must never accidentally return every customer's orders. |
| Ranges | Define inclusive and exclusive bounds and the time zone. | Consecutive exports can use an inclusive start and exclusive end. |
| Sorting | Allow only supported keys and directions. Specify defaults, tie-breakers, and placement of nulls. | `sort=-created_at` retains the ID tie-breaker. |
| Search | Distinguish exact filters from indexed text search. State when new records become visible. | After creating an order, use its authoritative lookup to confirm existence if search indexing lags. |
| Scope | Apply access restrictions before returning rows, counts, or suggestions. | A customer cannot discover another tenant's orders through a total count. |

Reuse the existing query syntax. Introduce a richer filter language only when callers need combinations that simple parameters cannot express.

## 13. Idempotency

Use [Make operations idempotent](../engineering-principles/references/idempotency.md) to trace where work becomes durable. Decide whether callers need a stable resource address, a business constraint, an idempotency key, or a combination.

Suppose the service commits `ord_42` but the connection drops before the response in section 7 arrives. This service retains completed results for 24 hours. Within that window the caller retries the same purchase with the same key and payload. The service returns the saved result identifying `ord_42`. A second intentional purchase of the same product uses a new key. Identical JSON alone cannot distinguish those intentions.

| Scenario | Contract for the example service |
| --- | --- |
| Same key, scope, and inputs after success | Authorize the caller and replay the recorded result without creating another order. Retrieve the order separately for its latest state. |
| Same key with different inputs after execution begins | Reject the mismatch and explain how to resolve the earlier operation. Never return another customer's saved response. |
| Concurrent duplicates | Allow one execution. Return a documented in-progress conflict to the other caller with guidance for retrying or checking status. |
| Validation fails before work begins | No order exists. This service leaves the key unused, so the caller can correct the request and retry with that key. |
| Key expires | Make the retention window explicit. Reconcile the original purchase before trying again. Enforce any one-order-per-checkout rule independently of key expiry. |
| External effect is uncertain | Preserve the downstream operation identity and a way to reconcile it. A timeout alone cannot establish that the charge failed. |

**Implementation check.** Scope keys by principal or tenant and operation. Define which request fields determine equivalence. If the order commits before a separate cache records the result, a crash between those writes can create a duplicate on retry. Where possible, commit the local change and its deduplication record together. A local transaction cannot cover an independent payment provider. Use that provider's replay or reconciliation mechanism.

The IETF `Idempotency-Key` proposal illustrates a quoted string key. Check the target service's accepted format, retention window, and replay behavior for both successes and failures.

The guarantee concerns the intended effect. Byte-for-byte response replay is one possible policy.

## 14. Retries and resilience

Retry only when the failure is plausibly transient, repeating the operation is safe, and the caller's deadline permits another attempt.

| Observation | Next step |
| --- | --- |
| Validation or authorization rejection | Correct the input or permissions. Repeating the unchanged request usually cannot help. |
| Connection drops after sending a write | Check the outcome or reuse the original operation identity within its supported window. |
| `429` or temporary `503` | Respect `Retry-After` when supplied. If the wait exceeds the remaining budget, stop and surface the condition. |
| A write returns `500` and its outcome is unknown | Check the resource, request logs, or events before retrying. The same key may replay a saved error. A new key could duplicate a completed order. |
| Several writers contend for one record | Consider serializing those writes. Distinguish lock timeouts from ordinary throttling. |

Set per-attempt timeouts and bound total attempts and elapsed time. Stop on cancellation. Use capped exponential backoff with jitter to spread retries. Check SDK, worker, and gateway defaults so layers do not multiply attempts.

## 15. Authentication and authorization

Use the project's authentication middleware. Verify permissions at the operation and data boundaries. Apply the same rules to secondary paths such as exports, expansions, and replayed responses.

| Question | Order example |
| --- | --- |
| Who is calling? | Validate credentials for this service and establish the principal and tenant from trusted context. |
| Can they perform this operation? | A viewer may read orders but cannot cancel them. |
| Can they access this object? | Check `ord_42` belongs to an accessible account even when the caller knows its ID. |
| Which fields can they read or write? | A customer may edit a delivery note. Price and approval state remain server-managed. |
| What if access changed? | Recheck access before using a stored result, returning another page, or serving an export. |

Use HTTPS and least privilege. Keep secrets out of URLs, logs, and examples. Follow OAuth security guidance for delegated access and the project's existing rotation procedures for keys.

## 16. Security and resource limits

Use the [OWASP API Security Top 10](https://owasp.org/API-Security/editions/2023/en/0x11-t10/) to identify relevant risks. Check costs and sensitive business actions alongside request counts.

| Risk | Control | Example |
| --- | --- | --- |
| Excessive work | Bound payload size, batch length, page size, query cost, and concurrency. | One export request can touch millions of orders. |
| Amplified side effects | Limit costly actions by the relevant actor or resource. | Repeated confirmation requests should not send unlimited notifications. |
| Sensitive output | Select public fields explicitly and redact diagnostics. | A validation error must not echo payment credentials. |
| Untrusted destinations | Restrict outbound destinations and credentials using the project's trusted client policy. | Do not forward authorization headers to an arbitrary continuation URL. |
| Resource exhaustion | Define how callers discover and recover from limits. | Distinguish a request too large to accept from a temporary rate limit. |

## 17. Concurrency and caching

An idempotency key identifies repeated attempts at one edit. A version precondition protects against two different edits based on the same old state.

A client reads `ETag: "order-v7"`. Another client changes the delivery note. The first client attempts the following update.

```http
PATCH /orders/ord_42 HTTP/1.1
Host: api.example.com
Content-Type: application/merge-patch+json
If-Match: "order-v7"

{"delivery_note":"Leave at reception"}
```

Check the strong validator as part of applying the update. A stale `If-Match` normally results in `412`. Fetch current state and reconcile the edits before resubmitting. A service requiring preconditions can use `428` when one is missing. See RFC 9110 for `If-Match` semantics.

| Read behavior | Check |
| --- | --- |
| Conditional read | A matching `If-None-Match` on GET can return `304` without a response body. |
| Shared cache | Account for authorization and representation variants. `private` excludes shared caches. |
| Sensitive content | `no-store` directs caches to avoid storage. `no-cache` permits storage but requires validation before reuse. |
| Mutation | Verify the next read of the order and any cached list affected by its new state. |

Follow HTTP caching rules and the project's invalidation policy.

## 18. Asynchronous operations

Creating an order can return `201` even though shipping takes days. Use `202` when the requested work itself is still pending. For a long-running order export, supply a way to observe completion.

```http
HTTP/1.1 202 Accepted
Location: /operations/op_7
Retry-After: 5
Content-Type: application/json

{"id":"op_7","status":"pending"}
```

Define how the client polls, finds the result or terminal error, and recovers after a disconnect. State who may cancel work, when cancellation becomes impossible, and when results expire. Avoid creating a second job on a retry of the original request.
## 19. Webhooks and events

| Concern | Check | Example |
| --- | --- | --- |
| Authenticity | Verify the signature and check freshness according to the sender's contract before acting. | If the signature covers the raw request body, preserve the original bytes before parsing or transforming the payload. |
| Delivery | Durably accept work before acknowledging it. Respond promptly and defer lengthy processing. | Return success after the order event is safely queued. |
| Duplicates | Track processed events and protect the business effect under concurrent delivery. | Two deliveries of an order event trigger one shipment. |
| Ordering | Use an authoritative version or fetch current state if order is uncertain. | A late `order.created` event must not reopen a canceled order. |
| Recovery | Define schema versions, retry periods, redelivery, and how to reconcile missed events. | A consumer can retrieve `ord_42` after an outage. |

When a database update and event publication must agree, check how the project handles a crash between the two. A transactional outbox records the event alongside the order change in one transaction for later delivery. Consumers still need to handle duplicates.

## 20. Versioning and backward compatibility

Compare the existing and proposed contracts in both directions. Can an older request still succeed with its former meaning? Can an older consumer read the new result and make the right decision?

| Change | Consumer risk | Safer approach |
| --- | --- | --- |
| Add a default page limit to `GET /orders` | A client expecting all 500 orders silently processes 20. | Preserve existing behavior during migration. Offer opt-in pagination or a versioned alternative. |
| Rename a field or change its units | Existing clients drop the value or calculate the wrong amount. | Introduce a documented replacement and test consumers before retirement. |
| Introduce a new response state | A strict decoder fails or an exhaustive switch picks an unsafe fallback. | Test older clients with the new state and define unknown-state handling. |
| Tighten required inputs | Older clients omit the field. | Preserve previous semantics when absent if safe, or coordinate an explicit migration. |
| Change error status or shape | Existing retry or validation logic follows a different branch. | Test success and failure with a representative older client. |
| Shorten a replay window | Delayed retries can create duplicate effects. | Check actual retry schedules and publish the new guarantee before relying on it. |

Check defaults, sorting, nullability, permissions, webhook payloads, and generated clients alongside schema changes. Follow the service's existing version policy. For incompatible changes, document affected callers, overlap, migration steps, evidence of adoption, and retirement criteria. External clients may upgrade on a different schedule from internal ones.

Check how clients select API versions and whether webhook subscriptions use a separate version. Deprecation signals that a resource is or will be deprecated. Sunset communicates when it is expected to stop responding.

## 21. Observability

| Identifier in the example | Lifetime | Diagnostic question |
| --- | --- | --- |
| Request ID | One HTTP attempt | Which request produced this response? |
| Idempotency key | One logical operation across attempts | Were these retries of the same purchase? |
| Order ID | Lifetime of the order | Which resource should the caller retrieve? |
| Trace ID | Related work across services in a trace | Where was time spent or an error introduced? |

Document who generates each identifier and how long it remains valid. Before reusing a request ID across attempts, verify whether the service uses it for diagnostics, deduplication, or both.

Return a safe support identifier. Record the route template, status, duration, and useful error category with approved correlation fields. Keep secrets and raw payloads out of logs. Avoid per-order IDs as metric labels. Use [telemetry](../telemetry/SKILL.md) when adding or verifying traces.

## 22. Documentation and OpenAPI

Use the repository's existing OpenAPI source of truth when available. Change the source and regenerate derived artifacts through the project's workflow. Avoid introducing a second contract that can drift.

| Document | Include |
| --- | --- |
| Operation | Purpose, method, path, authentication, required permissions, and legal states |
| Input | Media type, required fields, defaults, limits, units, combinations, and omission behavior |
| Output | Status codes, headers, representations, stable problem identifiers, and recovery steps |
| Behavior | Ordering, consistency, replay scope and retention, preconditions, or completion guarantees where relevant |
| Examples | One realistic success and a likely failure. Show how to use the returned ID, next link, or support identifier. |

Run examples against safe fixtures when available. Check that the specification, documentation, samples, and any generated clients agree on the supported version.

## 23. Testing

Choose the smallest test that demonstrates the caller's actual risk. Exercise the HTTP boundary where routing, serialization, authorization, or middleware affects the result. Inspect durable effects when a response alone cannot establish correctness.

| Scenario | Exercise | Assert |
| --- | --- | --- |
| Creation | Send the request from section 6 and follow `Location`. | The order exists with the returned ID, correct owner, and quantity. |
| Validation | Submit quantities 0, 1, 20, and 21. | Boundaries succeed. Invalid requests identify the field and create no order. |
| Pagination | Insert or delete a row between pages and include tied timestamps. | Traversal respects the documented order and visibility guarantees. |
| Lost response | Commit the order, drop the response, and retry with the original key. | One order exists. Verify any downstream effect independently. |
| Concurrent retries | Start two requests with the same key, then try changed input. | One execution wins. The mismatch cannot overwrite the result. |
| Stale edit | Update twice from one initial version with different notes. | The stale write cannot silently erase the newer note. |
| Access control | Use separate tenant fixtures for direct reads, lists, and retries. | No protected data or side effects cross the tenant boundary. |
| Event delivery | Deliver a duplicate and a late event. | One shipment occurs and the newer state survives. |
| Compatibility | Run an older consumer against the proposed contract. | It handles new fields and still processes every expected order. |

Use [Focused TDD](../tdd/SKILL.md) for a reproducible bug or a test-first request. Run existing contract, schema, and integration checks relevant to the change. A schema diff alone cannot establish safe retries or unchanged defaults. In a read-only review, distinguish observed results from recommended tests.

## 24. Final check

Use only the applicable questions. Report concrete risks, evidence, and verification gaps.

- [ ] Can the caller predict the resource, operation, and resulting state?
- [ ] Are methods, statuses, units, writable fields, and omitted values unambiguous?
- [ ] For lists, are order, ties, limits, continuation, termination, and changing data covered?
- [ ] For writes, what happens after a lost response, simultaneous duplicate, or stale edit?
- [ ] Can software identify errors and can a developer recover without parsing prose?
- [ ] Are actions, objects, and fields authorized and resource costs bounded?
- [ ] Can existing consumers continue safely, including with changed defaults or new states?
- [ ] Do examples and tests demonstrate a successful call and the most consequential failure?
