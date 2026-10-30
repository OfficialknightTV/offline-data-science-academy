# Offline release validation

Run this from the Academy root in PowerShell:

```powershell
python scripts\final_validation.py
```

The command runs the local content validator, accessibility shell checks,
clean-database health smoke test, frontend syntax check, and the complete
Python regression suite. It must end with:

```text
ACADEMY FINAL VALIDATION: ALL OFFLINE GATES PASSED
```

## What the automated gate proves

- Authored lesson, exercise, assessment, dataset, project, career, notebook,
  and capstone files are structurally valid.
- Every released lesson passes a structural educational screen for explanatory
  sections, procedural guidance, and a learner self-check cue. This is a
  pre-review screen, not a substitute for human pedagogy review.
- Released prerequisite paths and dataset references are coherent.
- The application can seed a clean SQLite database and serve the core learner
  API without internet access.
- Assessment start/submit, project gating, capstone gating, and local Jupyter
  resource routes respond in a clean-database smoke journey.
- The desktop shell has document language, responsive metadata, labelled
  navigation, and visible keyboard focus styles.
- The complete regression suite passes.

## Review still required before calling the Academy complete

Automated checks do not certify educational quality or learner work. Before a
public release, a reviewer must manually verify:

1. A beginner can follow `docs/LEARNER_ACCESS.md` on a clean Windows account.
2. Desktop navigation is usable with keyboard and mouse.
3. Every released lesson explains both the concept and the procedure, with a
   meaningful practice task and feedback.
4. Project and capstone artifacts receive substantive analytical and human
   rubric review; structural markers are not a pass.
5. Backup, restore, close, reopen, and continue are tested on a second copy of
   the learner workspace.

Record reviewer name, date, environment, observed issues, and disposition in
the release notes before changing the final phase to complete.

Use [REVIEW_RECORD_TEMPLATE.md](REVIEW_RECORD_TEMPLATE.md) to capture that
evidence consistently.
