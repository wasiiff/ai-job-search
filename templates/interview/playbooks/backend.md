# Backend / API engineer interview playbook

**Use when:** backend, API, Node.js, NestJS, Express, services, databases, queues.
**Skip when:** the role is primarily UI or mobile - use those playbooks.

## What this round usually probes

- API design and data modelling under real constraints
- Databases: indexes, transactions, consistency, migrations
- Caching, queues and idempotency
- Auth, authorisation and multi-tenancy
- Observability and incident response

## Core question bank

### APIs
- "Design a REST API for [resource]. What are the hard endpoints?"
- "When do you choose REST vs GraphQL vs gRPC?"
- "How do you version an API without breaking old clients?"
- "What makes an endpoint idempotent?"
- "How do you handle partial failures in a request that touches three services?"

### Databases
- "Explain an index with an example from your own schema. When did it not help?"
- "What is a transaction and what isolation level do you actually use?"
- "How do you migrate a column on a large table with no downtime?"
- "When would you denormalise?"
- "Explain N+1 queries and how you found one."

### Caching and queues
- "You add Redis in front of the database. What can now go wrong?"
- "How do you invalidate a cache after a write?"
- "Design a job queue with retries. How do you avoid duplicate work?"
- "What is a poison message and how do you handle it?"
- "When is eventual consistency acceptable?"

### Auth and tenancy
- "Walk me through JWT auth and where you validate it."
- "How do you implement RBAC for three roles?"
- "How do you guarantee tenant A never reads tenant B's data?"
- "How do you rotate a secret without downtime?"

### Operations
- "What do you log, and what must you never log?"
- "A request is slow only in production. How do you investigate?"
- "Describe a rollback that went wrong or right."

## Design / system-design drills

- Design a rate-limited public API with quotas, burst control and clear 429 responses.
- Design a multi-tenant SaaS schema with row-level isolation and audit logs.
- Design an async pipeline: upload → validate → process → notify, with retries and dead letters.
- Design a leaderboard or counter system under heavy writes.

## Coding / DSA drills

- Token bucket / sliding window rate limiter.
- Implement bounded concurrency with a task queue.
- Merge two sorted paginated sources with stable ordering.
- Detect duplicate events in a stream within a time window.
- State complexity and durability assumptions before coding.

## STAR mapping

- "Performance problem" → query optimisation or caching with a measured before/after.
- "Reliability decision" → retry/idempotency/fallback story.
- "Architecture" → a service boundary you chose and would defend.
- "Security" → auth or tenancy fix with a concrete outcome.

## Honesty rules

- Never claim "scaled to X requests" without a source you can name.
- If a teammate owned the database migration, say what you did in it.
- Do not confuse a caching layer you configured with one you designed.

## Drills to queue

- DB | Index that didn't help and why
- API | Idempotent POST with retries
- Queues | Poison message handling
- Auth | Tenant isolation test you would write
- Coding | Sliding-window rate limiter
