# Interview playbooks

Generic, tracked, safe to commit: these files contain no candidate data, no employer names and no answers that belong to one person. They describe **what a role type tends to ask** so `/interview` and `/practice` can generate targeted prep instead of generic questions.

## Files

| Playbook | Use when the role mentions |
|---|---|
| `common.md` | any interview - always layered in |
| `ai-engineer.md` | LLM, AI engineer, ML engineer, agentic, RAG, prompt, model |
| `fullstack.md` | full stack, product engineer, MERN, Next.js + API |
| `frontend.md` | frontend, UI, React, Next.js, design engineer |
| `backend.md` | backend, API, Node, NestJS, platform services |
| `mobile.md` | mobile, React Native, Expo, iOS/Android |
| `web3.md` | Web3, blockchain, Solidity, Wagmi, Viem, DeFi |
| `platform-devops.md` | DevOps, SRE, platform, infrastructure, Docker, CI/CD, VPS, cloud |

## How selection works

1. `/interview` picks from the tracker row's role/title plus the archived posting's requirements; `/practice <role-type>` takes an explicit playbook, and `/practice <topic>` searches across all of them.
2. `common.md` is always included. Add exactly one or two role playbooks - more than that produces a scattered prep pack.
3. Each playbook's **Drills to queue** list is the input to `/practice`: a drill becomes an item in `documents/interview/practice/review-queue.json` with a next-review date.
4. Playbook questions are prompts, not scripts. Answers must still come from the candidate's real profile and STAR examples - never from a played-back "correct" answer.

## Structure of a playbook

- **Use when / skip when** - selection signals
- **What this round usually probes** - the competency clusters
- **Core question bank** - topic → concrete questions
- **Design / system-design drills** - open-ended prompts
- **Coding / DSA drills** - problem-shaped prompts with complexity targets
- **STAR mapping** - question type → story shape to prepare
- **Honesty rules** - role-specific boundaries (never invent scale, metrics or ownership)
- **Drills to queue** - `topic | question` lines

## Adding a role type

Copy the closest playbook, replace its question bank with prompts you can defend, add a row to the table above, and add a unit test that checks the new file parses. Do not put a company name or a personal answer in a playbook - those belong in the gitignored `documents/interview/` KB.
