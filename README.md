# MBANI Data Academy

A lightweight, offline-first learning platform built with Python's standard library and SQLite. It has no Ollama or AI-model dependency.

## Learning workspace

The MBANI dashboard brings together continue learning, a daily study plan, course
progress, recent activity and mastery evidence. Select Data Science, Data Analytics or AI Masterclass. All three paths are available
on the installed PC copy and Cloudflare, with shared learner progress. The 19 retained subject courses also have search/stage filters; open the coding laboratory for Python, SQL and knowledge
checks. Lessons link directly to practice and retain prerequisite gates.

Data Science and Analytics lessons include optional **Watch this explanation** cards
with curated YouTube references, suggested segments and practice prompts. AI Masterclass
uses written teaching and research references without a player. Bro Code is preferred where the
topic fits. Videos load on request; playback bookmarks and optional watched
markers sync with learner data. Written lessons and practice remain usable
offline. See [video support](docs/VIDEO_SUPPORT.md) and the
[lesson coverage map](docs/VIDEO_COVERAGE.md).

Open **Certificates** for separate Data Science, Data Analytics and AI Masterclass
course awards, the existing subject awards and the separate whole-Academy award,
with saved records and print-ready PDF designs. Every new certificate includes a vector
QR opening its minimal public verification record. The separate MBANI creator record
has a public QR verification page. See [certificates](docs/CERTIFICATES.md) for
completion rules, privacy and print masters.

Choose **Appearance** above the workspace for system, light or dark themes. In
**Settings**, adjust reading size and motion, inspect storage, or download a
portable backup. Preferences sync with learner data. Unsubmitted practice drafts
stay in the current browser.

The supplied MBANI-only wordmark is preserved as a locked vector master in
[brand/MBANI_PARENT_MASTER.svg](brand/MBANI_PARENT_MASTER.svg). See the
[implementation report](docs/LEARNING_EXPERIENCE_REPORT.md) for the audit,
reference analysis, validation and limitations.

See [Analytics release](docs/ANALYTICS_RELEASE.md), [AI candidate](docs/AI_MASTERCLASS_RELEASE.md)
and the [AI research register](docs/AI_RESEARCH_REGISTER.md) for scope and verification limits.

## Use on your PC and online

The private online Academy runs independently on Cloudflare:
[Open the Academy](https://offline-data-science-academy.muhammadokouya.workers.dev).
Sign in with the owner email through Cloudflare Access.

Keep using `START_ACADEMY.cmd` on your PC. With this PC's ignored device
configuration present, progress and learner workspace files sync every 15 seconds
while the local Academy is running. Offline work stays on the PC until it can
reconnect. Open **Cloud sync** in the sidebar to see status or request a sync.
If both copies changed independently, both are backed up and you choose which
progress to continue with; concurrent assessment attempts are not silently merged.

See [local and cloud operation](docs/CLOUDFLARE.md) for deployment, recovery,
device pairing, and current limits.

## Quick start (Windows)

After installing Python 3.11 or later, double-click `START_ACADEMY.cmd` to start the Academy, then open the address it displays. For installation verification or manual startup, use:

```powershell
cd offline-data-science-academy
powershell -ExecutionPolicy Bypass -File .\scripts\verify_install.ps1
python -m backend.app
```

Open `http://127.0.0.1:8000`. All learning content and learner progress stay on the local machine in `database/academy.db` (created on first run).

For beginner-friendly installation, backup, restore, update, and troubleshooting instructions, read [the learner access guide](docs/LEARNER_ACCESS.md).

Before a release, run the complete offline gate:

```powershell
python scripts\final_validation.py
```

It checks documentation, content, accessibility shell requirements, startup,
frontend syntax, and the full regression suite. See [release validation](docs/RELEASE_VALIDATION.md)
and the [review record template](docs/REVIEW_RECORD_TEMPLATE.md) for the
remaining human review requirements.

## Phase 1 scope

This foundation includes the local web app, SQLite migrations, structured curriculum/lesson content, a learner dashboard, lesson reader, completion tracking, and tests. Tool onboarding begins with PowerShell, Python, VS Code, and Git, each with setup, practical workflow, troubleshooting, and independent practice. It also includes locally persisted exercises, progressive hints, real execution of a constrained beginner Python subset, and mastery evidence that is deliberately separate from lesson completion. See [learning invariants](docs/LEARNING_INVARIANTS.md).

## Architecture

- `backend/`: dependency-free HTTP API, database migrations, repositories, and services.
- `frontend/`: static, responsive local UI served by the backend.
- `content/`: editable JSON curriculum and Markdown lesson bodies; content never lives only in Python code.
- `database/`: generated SQLite learner state (ignored by Git).
- `tests/`: standard-library automated tests.

Run tests with `python -m unittest discover -s tests -v`.

See [Analytics and AI delivery validation](docs/ADDITION_DELIVERY_VALIDATION.md) for release verification, learner preservation evidence and Cloudflare deployment details.
