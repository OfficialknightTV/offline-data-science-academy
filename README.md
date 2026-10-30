# Offline Data Science Academy

A lightweight, offline-first learning platform built with Python's standard library and SQLite. It has no Ollama or AI-model dependency.

## Quick start (Windows)

After installing Python 3.10 or later, double-click `START_ACADEMY.cmd` to start the Academy, then open the address it displays. For installation verification or manual startup, use:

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
