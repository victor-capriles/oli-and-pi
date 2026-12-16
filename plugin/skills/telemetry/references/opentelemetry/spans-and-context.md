# OpenTelemetry spans and context

## Choose a span kind

Use the span kind that matches the operation's role. [OpenTelemetry SpanKind](https://opentelemetry.io/docs/specs/otel/trace/api/#spankind).

| Kind | Example |
| --- | --- |
| `INTERNAL` | Validate an order inside the application with `order.validate`. |
| `SERVER` | Handle an incoming HTTP `POST /orders` request. |
| `CLIENT` | Call the inventory service over HTTP. |
| `PRODUCER` | Publish a notification when the send span supplies the message creation context. |
| `CONSUMER` | Process a notification delivered to the worker. |

Use the messaging conventions for the specific queue operation. For example, pulling messages from a broker uses a `CLIENT` receive span. [OpenTelemetry messaging span conventions](https://opentelemetry.io/docs/specs/semconv/messaging/messaging-spans/#span-kind).

## Carry context across boundaries

Check whether the existing HTTP and messaging instrumentation already injects and extracts context before adding either step manually.

- **HTTP.** Where propagation needs to be added, use the configured W3C propagator to inject `traceparent` and any `tracestate` into outgoing headers. Extract the context before starting the server span so it can continue the request trace. [OpenTelemetry context propagation](https://opentelemetry.io/docs/concepts/context-propagation/) and [W3C Trace Context](https://www.w3.org/TR/trace-context/).
- **Queues.** Use the queue adapter's supported carrier to attach the producer's message creation context and extract it in the consumer. For a batch, link the receive or process span to each message's creation context. A single-message consumer may use that context as its parent. [OpenTelemetry messaging span conventions](https://opentelemetry.io/docs/specs/semconv/messaging/messaging-spans/).

Follow the project's trust policy for context crossing external boundaries. Keep credentials out of baggage, which instrumentation can forward in request headers. [Baggage security considerations](https://opentelemetry.io/docs/concepts/signals/baggage/#baggage-security-considerations).

### HTTP example

Use this pattern at boundaries that lack automatic instrumentation. The project provides `send_inventory_request`, `load_inventory`, and normalized incoming headers.

```python
from opentelemetry import propagate, trace
from opentelemetry.trace import SpanKind

tracer = trace.get_tracer(__name__)

def request_inventory():
    with tracer.start_as_current_span("GET", kind=SpanKind.CLIENT):
        headers = {}
        propagate.inject(headers)
        return send_inventory_request(headers=headers)

def handle_inventory(headers):
    parent = propagate.extract(headers)
    with tracer.start_as_current_span(
        "GET /inventory", context=parent, kind=SpanKind.SERVER
    ):
        return load_inventory()
```

The client injects its active span context, and the server uses the extracted context as its parent. [Python context propagation](https://opentelemetry.io/docs/languages/python/propagation/).

### Batched consumer example

The queue adapter provides `message.headers` as the metadata carrier. The project implements `process_notifications`.

```python
from opentelemetry import propagate, trace
from opentelemetry.context import Context
from opentelemetry.trace import Link, SpanKind

tracer = trace.get_tracer(__name__)

def process_batch(messages):
    links = []
    for message in messages:
        creation = propagate.extract(message.headers, context=Context())
        span_context = trace.get_current_span(creation).get_span_context()
        if span_context.is_valid:
            links.append(Link(span_context))

    with tracer.start_as_current_span(
        "process notifications", kind=SpanKind.CONSUMER, links=links
    ):
        return process_notifications(messages)
```

The batch span keeps its active parent, if any, and links to each valid message creation context. [Python span links](https://opentelemetry.io/docs/languages/python/instrumentation/#adding-links) and [messaging span conventions](https://opentelemetry.io/docs/specs/semconv/messaging/messaging-spans/).
