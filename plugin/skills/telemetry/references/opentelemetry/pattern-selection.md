# OpenTelemetry pattern selection

## Set up tracing

Reuse the project's configured instrumentation, tracer provider, context manager, and propagators. The application owns SDK initialization, the `service.name` resource attribute, and exporter configuration. When automatic instrumentation already configures the SDK, use that setup. Reusable libraries use the OpenTelemetry API and rely on the application's provider. [Code-based instrumentation](https://opentelemetry.io/docs/concepts/instrumentation/code-based/) and [service resources](https://opentelemetry.io/docs/concepts/resources/).

Use automatic instrumentation for supported framework and client boundaries. Inspect a representative trace to see which operations it already covers. [Automatic instrumentation](https://opentelemetry.io/docs/concepts/instrumentation/zero-code/).

## Create an application span

Add a span when the existing instrumentation misses work you need to understand, such as order validation. Use a stable name like `order.validate`. Start it from the current context, make it active for the validation work, and end it even if validation fails. [OpenTelemetry tracing API](https://opentelemetry.io/docs/specs/otel/trace/api/).

Record the outcome of the whole operation. Mark the span as an error if validation ultimately fails. Leave the status unset when validation succeeds, including after a retry. [Recording errors](https://opentelemetry.io/docs/specs/semconv/general/recording-errors/).

Both examples use the application's initialized tracer provider and assume the `orders` module provides the async validation function.

**Python**

```python
from opentelemetry import trace
from orders import validate_order

tracer = trace.get_tracer(__name__)

async def validate_with_trace(order):
    with tracer.start_as_current_span("order.validate"):
        return await validate_order(order)
```

The context manager ends the span and marks a failure that escapes the block. [Python instrumentation](https://opentelemetry.io/docs/languages/python/instrumentation/).

**TypeScript**

```ts
import { SpanStatusCode, trace } from "@opentelemetry/api";
import { validateOrder, type Order } from "./orders";

const tracer = trace.getTracer("orders");

function validateWithTrace(order: Order) {
  return tracer.startActiveSpan("order.validate", async (span) => {
    try {
      return await validateOrder(order);
    } catch (error) {
      span.setStatus({ code: SpanStatusCode.ERROR });
      throw error;
    } finally {
      span.end();
    }
  });
}
```

Await validation inside the callback so the span covers the full operation. [JavaScript instrumentation](https://opentelemetry.io/docs/languages/js/instrumentation/).
