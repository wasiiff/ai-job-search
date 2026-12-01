# Frontend interview playbook

**Use when:** frontend, UI engineer, React, Next.js, design engineer, web performance.
**Skip when:** the round is mostly API/database work - use backend.md.

## What this round usually probes

- React/Next.js mental model (rendering, state, effects, hydration)
- Performance and Core Web Vitals, not just "it feels fast"
- Accessibility and semantic HTML
- State management and data fetching patterns
- Visual/detail judgment and collaboration with design

## Core question bank

### React fundamentals
- "Explain the difference between client and server components. When do you choose each?"
- "What causes a re-render, and how do you prevent an unnecessary one?"
- "When would you use useMemo/useCallback, and when is that premature?"
- "Describe a useEffect race and how you fixed it."
- "What is hydration mismatch and how do you debug it?"

### Data and state
- "Server state vs client state - where is the boundary?"
- "How do you handle stale data after a mutation?"
- "Explain optimistic UI and rollback."
- "When do you lift state up, and when do you use a store?"
- "How do you avoid a waterfall of requests?"

### Performance
- "What are Core Web Vitals and what actually improves them?"
- "Your list renders 10,000 rows - what do you do?"
- "How do you debug a slow first paint?"
- "When do you code-split, and what are the costs?"
- "Explain image optimisation in Next.js and what it changes."

### Accessibility and quality
- "How do you make a modal accessible?"
- "What does keyboard navigation require beyond tabIndex?"
- "How do you test UI changes without brittle snapshots?"
- "How do you keep a design system consistent across a team?"

## Design / system-design drills

- Design a component library: tokens, primitives, composition, theming, versioning.
- Design a form-heavy flow with validation, autosave and error recovery.
- Design a real-time dashboard with streaming updates and bounded re-renders.
- Design a multi-tenant white-label UI with theming and feature flags.

## Coding / DSA drills

- Debounce an input and cancel in-flight requests (cleanup matters).
- Virtualise a long list; explain the windowing math.
- Implement a focus trap for a dialog.
- Flatten a nested comment tree into a renderable structure.
- State complexity and accessibility considerations before coding.

## STAR mapping

- "Hardest UI bug" → a hydration, race or layout issue with a diagnostic path.
- "Performance win" → a measured Web Vitals or render-count improvement.
- "Design collaboration" → a story where you pushed back or simplified with a better outcome.
- "Accessibility" → a concrete fix and who it helped.

## Honesty rules

- A Lighthouse score is a snapshot, not proof of performance - name conditions.
- Do not claim you designed a system you only consumed.
- If you have not worked on accessibility deeply, say where your knowledge starts.

## Drills to queue

- React | Server vs client components: choose for three features
- React | Diagnose a useEffect race
- Performance | Debug a slow first paint in order
- A11y | Make a modal keyboard-accessible
- Coding | Debounce with request cancellation
