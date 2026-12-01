# Mobile engineer interview playbook

**Use when:** mobile, React Native, Expo, iOS, Android, cross-platform app work.
**Skip when:** the role is web-only - use frontend.md.

## What this round usually probes

- Cross-platform tradeoffs and when you drop to native
- App lifecycle, offline behaviour and device constraints
- Navigation, state persistence and release pipelines (EAS/TestFlight/Play)
- Performance on low-end devices
- Whether you shipped to real users, not just a simulator

## Core question bank

### React Native / Expo
- "Explain the bridge / JSI boundary and when it matters to you."
- "When do you write a native module instead of using JS?"
- "How do you structure navigation in a medium app?"
- "What is EAS Build and what problem does it solve?"
- "How do you handle deep links?"

### Offline and data
- "Design offline-first behaviour for a form-heavy app."
- "How do you reconcile local changes after reconnecting?"
- "Where do you persist tokens securely on device?"
- "How do you handle app restarts mid-flow?"

### Performance and UX
- "Your list janks on low-end Android. What do you measure first?"
- "How do you reduce bundle size and startup time?"
- "Explain image caching and memory pressure."
- "How do you keep the UI responsive during a heavy task?"
- "What accessibility basics do you cover in a mobile app?"

### Release and operations
- "Walk me through a release from commit to store."
- "How do you stage a rollout and roll back a bad build?"
- "How do you collect crashes and triage them?"
- "How do you handle a forced update for an old client?"

## Design / system-design drills

- Design a real-time voice/messaging feature with reconnects and clear failure states.
- Design an app with role-based screens and an expired-session flow.
- Design push notifications with deep links and de-duplication.
- Design a feature that must work offline for a day and sync safely.

## Coding / DSA drills

- Paginated list with stable keys and deduplication across refetches.
- Debounced search with cancellation when the screen unmounts.
- Implement a retry-with-backoff wrapper for a flaky API call.
- Flatten a nested navigation tree; state complexity.

## STAR mapping

- "Hardest technical challenge" → real-time, native boundary or offline story.
- "Working in a sensitive domain" → healthcare/fintech constraints and what you changed.
- "Failure state" → a reconnect or expired-token flow you designed.
- "Shipped end to end" → build, release and monitored a real app.

## Honesty rules

- A simulator demo is not a store release - say which it was.
- Do not claim platform-specific expertise you only read about.
- Name what you personally built in a team app.

## Drills to queue

- Offline | Conflict resolution after reconnect
- Native | When to drop from JS to a native module
- Release | Staged rollout and forced-update flow
- Performance | Diagnose list jank on low-end Android
- Coding | Retry with backoff on a flaky API
