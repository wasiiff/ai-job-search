# Custom Templates

This folder holds user-registered templates (LaTeX, Typst, or any other toolchain with a declared compile command), managed by the `/add-template` command. The framework works out of the box with its stock templates (moderncv for CVs, `cover.cls` for cover letters) — this folder only gets content when you register your own.

## Layout

```
templates/
├── cv/
│   └── <template-name>/
│       ├── template.<ext>  # Profile-agnostic skeleton ([PLACEHOLDER] tokens), e.g. template.tex or template.typ
│       ├── TEMPLATE.md      # Manifest: source extension, compile command, fonts, page limit, style rules, pitfalls
│       ├── *.cls / *.sty    # Custom class/style files, or Typst packages (if the template needs them)
│       └── fonts/           # Bundled font files (if not using system fonts)
├── cover_letters/
│   └── <template-name>/
│       └── (same layout)
└── interview/                   # tracked, generic interview assets (no personal data)
    ├── playbooks/               # role-type question banks used by /interview and /practice
    └── scaffolds/               # starting files for the gitignored documents/interview/ KB
```

## How it works

- `/add-template` interviews you for the template's instructions (source extension, compile command, fonts, style rules, page limit), stores the files here, and runs a mandatory test compile before registering anything.
- Activating a template adds a managed block to `05-cv-templates.md` or `06-cover-letter-templates.md`, which is what `/apply` reads when drafting and compiling — no other wiring needed.
- `/add-template --list` shows registered templates; `/add-template --use <name>` switches; `/add-template --use default` reverts to the stock templates.

Templates are stored with `[PLACEHOLDER]` tokens instead of personal data, so they are safe to commit and share.

The `interview/` subtree is different: it is not registered by `/add-template`. It holds role-type playbooks (`common`, `ai-engineer`, `fullstack`, `frontend`, `backend`, `mobile`, `web3`, `platform-devops`) and the scaffolds copied into `documents/interview/` by `python3 tools/interview_kb.py init`. Personal answers and mock scores never come here - they stay in the gitignored KB.
