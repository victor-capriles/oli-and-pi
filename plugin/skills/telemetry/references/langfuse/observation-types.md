# Langfuse Observation Types

Langfuse supports multiple observation types so traces can communicate intent, not just duration. Use the most specific type that matches the work being recorded.

## Available Types

See the [Langfuse observation types reference](https://langfuse.com/docs/observability/features/observation-types) for the supported types.

| Type | Use it for |
| --- | --- |
| `event` | Discrete events in a trace that do not need to represent a duration |
| `span` | General timed units of work when no more specific type fits |
| `generation` | AI model generations, including prompts, token usage, and costs |
| `agent` | Components that decide application flow and may call tools with LLM guidance |
| `tool` | Tool calls, such as external API calls or service helpers |
| `chain` | Links between steps where one stage passes context to another |
| `retriever` | Retrieval work such as vector search, search APIs, or database lookup |
| `evaluator` | Functions that assess relevance, correctness, or helpfulness |
| `embedding` | Embedding generation calls, including model, tokens, and cost metadata |
| `guardrail` | Safety or policy checks that detect malicious content, jailbreaks, or constraint violations |

## Selection Notes

- Use `span` as the fallback when a timed unit of work is real but not semantically specialized.
- Prefer `generation`, `agent`, `tool`, `retriever`, `evaluator`, `embedding`, or `guardrail` over `span` when the observation clearly fits one of those categories.
- Use `event` when you want a trace marker without implying a duration.
- Keep observation names stable and descriptive so repeated traces group naturally in Langfuse views.
