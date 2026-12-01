# Full-stack / product engineer interview playbook

**Use when:** full stack, product engineer, MERN, "ship end to end", small-team ownership, Next.js + API.
**Skip when:** the role is narrowly frontend, backend or mobile - use that playbook too, but make it primary.

## What this round usually probes

- Can you own a feature from idea to production, including the boring parts
- API design, data modelling and UI state as one coherent system
- Deployment, environments, CI/CD and observability
- Prioritisation: what you cut when time is short
- Whether "I built it" means you actually operated it

## Core question bank

### Product and ownership
- "Tell me about a feature you owned end to end. What did you not do yourself?"
- "How do you turn a vague request into a shippable slice?"
- "What did you cut to hit a deadline, and how did you decide?"
- "How do you know a feature is done?"

### API and data
- "Design the API for [core resource]. How do you handle versioning?"
- "When would you use a cursor instead of page numbers?"
- "Explain an idempotency key and when you need one."
- "How do you model multi-tenant data safely?"
- "When do you reach for a cache, and what invalidates it?"

### Frontend/backend seam
- "How do you keep UI types in sync with the API?"
- "Explain optimistic updates and how you roll them back."
- "Where do you put auth checks: client, server, or both?"
- "How do you handle a slow third-party call in a page render?"

### Delivery and operations
- "Walk me through your deploy pipeline from push to production."
- "How do you roll back a bad release?"
- "What do you monitor after a deploy?"
- "How do you handle migrations with no downtime?"
- "Describe an incident you caused or fixed. What changed after?"

## Design / system-design drills

- Design a small marketplace: listings, search, orders, payments, and the states a buyer sees.
- Design a multi-role dashboard (admin, member, guest) with JWT + RBAC.
- Design a notification system with email/in-app channels and retry semantics.
- Design a feature-flag system that lets you disable a broken feature without a deploy.

## Coding / DSA drills

- Cursor-based pagination with stable ordering under inserts.
- Debounce/throttle a search input and cancel stale requests.
- Implement a retry wrapper with exponential backoff and jitter.
- Design a queue worker that is safe to run twice (idempotency).
- State complexity and failure modes before coding.

## STAR mapping

- "Shipped end to end" → a project where you did code, deploy and operate.
- "Performance problem" → a caching or query optimisation with a measured number.
- "Working with others" → a review/design disagreement that changed the implementation.
- "Fast learning" → a stack you picked up for a real deadline.

## Honesty rules

- "Full stack" does not mean you own every layer equally - name the depth honestly.
- Do not claim on-call or production ownership you did not have.
- A side project with no users is a side project, not production scale.

## Drills to queue

- Product | Cut scope for a one-week deadline and justify it
- API | Design an idempotent create endpoint
- Data | Cursor pagination under concurrent inserts
- Delivery | Roll back a bad release without data loss
- Coding | Retry with backoff and jitter
