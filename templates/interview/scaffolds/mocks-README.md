# Mock history

One file per mock session, named `<company-or-topic>_<stage>_<YYYY-MM-DD>.md`, kept as history. This folder is gitignored.

Suggested structure:

```markdown
# Mock: <Company or topic> — <stage> — YYYY-MM-DD

**Playbook:** <role-type>
**Questions asked:** <list>
**Scores** (structure / evidence / correctness / concision, 1-5 each): <n>/<n>/<n>/<n>

## What worked
-

## What to sharpen
-

## STAR examples that should have been used
-
```

Scores are coaching signals, not grades. A missed question belongs in `kb/question-log.json` (via `add-question`) and its topic in `practice/review-queue.json` (via `queue-add`), so the next session starts from it.
