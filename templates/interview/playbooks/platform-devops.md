# Platform / DevOps / infrastructure interview playbook

**Use when:** DevOps, SRE, platform, infrastructure, Docker, CI/CD, VPS, cloud, observability.
**Skip when:** the role writes only application code - borrow the deploy questions from here instead.

## What this round usually probes

- What you actually operated, not just what you configured once
- Linux, networking, Docker, reverse proxies, TLS, backups
- CI/CD design, rollbacks and secrets handling
- Incident response, monitoring and capacity
- Cost and reliability tradeoffs on small teams

## Core question bank

### Linux and networking
- "A site is down. What do you check in the first five minutes?"
- "Explain DNS resolution and how you debug a bad record."
- "What does Nginx reverse proxy do, and why put it in front of an app?"
- "How do you inspect a process holding a port?"
- "Explain TCP vs UDP with an example from your work."

### Containers and deployment
- "Explain the difference between a container and a VM."
- "How do you keep a Docker image small and reproducible?"
- "Design a Docker Compose setup for an app, DB and reverse proxy."
- "How do you pass secrets into a container safely?"
- "What is a health check and how does it drive a restart?"

### CI/CD
- "Walk me through a pipeline from push to production."
- "How do you roll back a bad release with no downtime?"
- "How do you handle database migrations in a deploy?"
- "What must never be stored in a Git repository?"
- "How do you prevent two deploys from running at once?"

### Reliability and operations
- "What do you monitor, and what page do you check first?"
- "Describe an incident you handled. What was the root cause and what changed?"
- "How do you design backups and prove they restore?"
- "How do you handle certificate renewal?"
- "When do you scale up versus scale out?"

### Cloud / VPS
- "You inherit a VPS with no documentation. What do you inventory first?"
- "How do you restrict SSH access and audit it?"
- "Explain a firewall rule you wrote and what it blocked."
- "How do you keep costs predictable on a small cloud footprint?"

## Design / system-design drills

- Design a deployment for a small web product: VPS, Docker, Nginx, TLS, CI, backups.
- Design a zero-downtime release with migrations and a tested rollback.
- Design an observability stack with logs, metrics and alert thresholds that don't cry wolf.
- Design a multi-environment setup (dev/staging/prod) with isolated secrets.

## Coding / DSA drills

- Write a shell script that checks a service, restarts it and logs the outcome.
- Parse a large log file for error rates by minute (streaming, bounded memory).
- Implement a retry with backoff and jitter for a flaky CLI call.
- State complexity and failure modes for each script.

## STAR mapping

- "Incident" → a real outage with timeline, root cause and permanent fix.
- "Ownership" → a server or pipeline you ran, not just helped with.
- "Automation" → a script that removed a recurring manual task, with time saved.
- "Security" → a specific hardening change and how you verified it.

## Honesty rules

- "I managed servers" means name the servers, OS, services and what you changed.
- Do not claim an uptime number without a source.
- Never paste a real token, IP or internal hostname into an interview answer in this repo.

## Drills to queue

- Ops | First five minutes of an outage
- Docker | Small reproducible image and health checks
- CI | Rollback with migrations
- Security | Secrets handling in CI and containers
- Coding | Log error-rate script with bounded memory
