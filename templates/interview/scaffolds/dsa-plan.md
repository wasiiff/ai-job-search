# Technical topic plan

Coverage map for coding, system design and role-specific drills. Confidence is 1 (never reviewed) to 5 (could teach it). Update it through `/practice` → `queue-record`, not by rewriting the table.

| Topic | Playbook | Confidence | Last reviewed | Next review | Evidence / notes |
|---|---|---|---|---|---|
| | | 1 | | | |

## How to fill this in

1. Run `/practice <role-type>` after a `/interview` prep pack, or `/practice <topic>` for a single weak area.
2. Each drill becomes an item in `practice/review-queue.json`; its due date is computed from the confidence you record.
3. Re-run `python3 tools/interview_kb.py render` to refresh `practice/review-queue.md` from the JSON.

## Topic prompts by family

- **Algorithms baseline:** hashing, two pointers, sliding window, binary search, BFS/DFS, heaps, prefix sums, dynamic programming.
- **Data modelling:** indexes, transactions, isolation, eventual consistency, idempotency, multi-tenancy.
- **System design:** queues, caching, rate limiting, streaming, observability, failure modes, cost tradeoffs.
- **Role-specific:** see `templates/interview/playbooks/<role>.md` for AI, frontend, backend, mobile, Web3 and platform work.
