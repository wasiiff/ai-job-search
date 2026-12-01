# AI engineer interview playbook

**Use when:** AI engineer, LLM engineer, ML engineer, agentic systems, RAG, prompt engineering, model platform.
**Skip when:** the role is a traditional backend/frontend role with only a passing LLM mention - use that playbook and borrow two questions.

## What this round usually probes

- Can you build an LLM feature that survives production, not just a demo
- RAG design and evaluation, not just "we used a vector DB"
- Agent reliability: tool calling, loops, guardrails, human handoff
- Cost, latency and failure modes: streaming, retries, fallbacks, model routing
- Whether you can tell a real metric from a vibe

## Core question bank

### LLM application architecture
- "Walk me through an LLM feature you shipped, from request to response."
- "Where do you put the model call: client, API, or worker? Why?"
- "How do you keep prompts and model versions under version control?"
- "How would you route between cheap and expensive models?"
- "What do you log for an LLM request, and what must you never log?"

### RAG
- "Design a RAG pipeline for private documents. Walk me through ingestion to answer."
- "How do you choose chunk size and overlap? What breaks if you get it wrong?"
- "Retrieval is returning irrelevant chunks - how do you debug it?"
- "When would you add reranking? What does it cost?"
- "How do you cite sources and prevent hallucinated citations?"
- "How do you handle documents that change?"

### Agents and tool calling
- "Design an agent that books meetings. Where do you put guardrails?"
- "How do you stop an agent loop from running forever or repeating a tool call?"
- "What happens when a tool returns malformed output?"
- "When would you not use an agent?"
- "How do you design human-in-the-loop handoff?"

### Evaluation and quality
- "How would you evaluate a RAG answer without a human reading every one?"
- "What does a good eval set look like? How big, who labels it?"
- "Explain precision/recall tradeoffs for retrieval in plain language."
- "How do you catch regressions when you change the prompt?"
- "What would you measure with LangSmith or an equivalent tool?"

### Safety and failure
- "Explain prompt injection with an example. What defences actually help?"
- "How do you prevent data leakage between tenants?"
- "The model provider times out during a user request - what does the user see?"
- "How do you design a fallback when the model is unavailable?"
- "What is your policy for PII in prompts and logs?"

## Design / system-design drills

- Design a multi-tenant LLM gateway: auth, quotas, rate limits, model routing, observability.
- Design an agentic support bot with escalation, audit trail and rollback.
- Design an async document-processing pipeline with retries, deduplication and idempotency.
- Design a caching layer for embeddings and retrieved context; discuss invalidation.
- Design a streaming response path with backpressure and client disconnect handling.

## Coding / DSA drills

- Batch async API calls with a concurrency limit and per-call timeout (promise pool).
- Implement a token-bucket rate limiter for model calls.
- Streaming: parse newline-delimited tokens from a chunked response; handle partial lines.
- Deduplicate retrieved chunks while preserving rank order (O(n)).
- Top-k similarity search over embeddings; discuss exact vs approximate (HNSW) tradeoffs.
- State complexity before coding; discuss memory for large embedding sets.

## STAR mapping

- "Reliability decision" → a fallback or failure-state story with a concrete result.
- "Hardest technical challenge" → real-time or agent-loop problem with a measured outcome.
- "Measurable impact" → a pipeline that got faster or cheaper, with the number and how it was measured.
- "Architecture you designed" → a model layer or pipeline where a change did not require UI rewrites.

## Honesty rules

- Never claim an eval number without naming the set and method.
- "We used RAG" is not an achievement; say what you personally designed and measured.
- Do not present a demo as production traffic.
- If you have not deployed a model yourself, say so and describe the closest real work.

## Drills to queue

- RAG | Debug irrelevant retrieval in five steps
- Evals | Design an eval set and a regression gate for a prompt change
- Agents | Stop a tool-calling loop safely; when do you escalate to a human?
- Safety | Prompt injection example and three defences
- Cost | Route between two models and justify the tradeoff
- Coding | Async batch with concurrency limit and timeout
