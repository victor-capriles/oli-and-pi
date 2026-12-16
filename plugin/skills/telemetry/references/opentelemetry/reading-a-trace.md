# Reading an OpenTelemetry trace

## Verify the request path

For example, send the documented order request that calls an inventory service and publishes a notification job. In the configured backend or export, check that the inventory HTTP server span shares the HTTP client span's trace ID and names it as parent. Follow the message context to the notification worker through its span link or configured parent relationship. Check the relevant durations and any error detail the test request should produce.

```text
Order trace A
`-- SERVER POST /orders
    |-- CLIENT GET
    |   `-- SERVER GET /inventory
    `-- PRODUCER send notifications (span A1)

Worker trace B
`-- CONSUMER process notifications
    `-- Link to trace A, span A1
```

The HTTP server span is a child of the client span in trace A. The notification worker can run in trace B and link back to the producer. A batch can include links to several traces. [OpenTelemetry span links](https://opentelemetry.io/docs/specs/otel/trace/api/#specifying-links).

If the worker appears without a link, inspect the message metadata at send and receive. Check that the producer injects the creation context and the consumer extracts it from the same fields. If extraction yields a valid context, check that the exported consumer span has a link with the producer's trace and span IDs. [Messaging context propagation](https://opentelemetry.io/docs/specs/semconv/messaging/messaging-spans/#context-propagation).

## Troubleshoot missing spans

1. Check that the application's SDK is initialized, the request reaches the code that starts and ends the span, and the sampler keeps the test trace. [OpenTelemetry tracing SDK](https://opentelemetry.io/docs/specs/otel/trace/sdk/).
2. Try a console span exporter in the local development setup and look for the finished span. [Standard output span exporter](https://opentelemetry.io/docs/specs/otel/trace/sdk_exporters/stdout/).
3. If the span appears locally, follow the configured export route to the backend. When that route uses a Collector, check that its traces pipeline receives and forwards the span, then look it up by service or trace ID in the backend. [Collector troubleshooting](https://opentelemetry.io/docs/collector/troubleshooting/).
