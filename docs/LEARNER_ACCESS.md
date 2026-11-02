# Learner access, installation, and startup guide

This guide is for a Windows learner starting from zero. The Academy is a local application: it runs on your own computer and stores your progress there. An internet connection is not needed after the Academy files and Python are installed.

## 1. First-time installation

1. Place the `offline-data-science-academy` folder somewhere you control, such as `Documents\offline-data-science-academy`. Do not put it in a protected Windows system folder.
2. Install Python 3.10 or later from the official Python installer if neither `python --version` nor `py --version` works. During installation, select **Add Python to PATH**.
3. Open PowerShell: press Windows, type `PowerShell`, then press Enter.
4. Move to the Academy folder. For example:

   ```powershell
   cd "C:\Users\YourName\Documents\offline-data-science-academy"
   ```

5. Verify Python and the Academy:

   ```powershell
   python --version
   python scripts\academy_health.py
   ```

The initial version has no external Python packages to install. You can run the beginner-friendly Windows verifier:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\verify_install.ps1
```

A successful health check ends with `ACADEMY HEALTH: OK` and the verifier ends with `INSTALLATION CHECK: OK`.

## 2. Start and access the Academy

After first-time installation, you can double-click `START_ACADEMY.cmd` in the Academy folder. It opens the server in a command window and displays the local browser address. Keep that window open while learning. This launcher uses the folder it is stored in, so you do not need to type a folder path. The manual commands below remain available.

From the Academy folder, start the local server:

```powershell
python -m backend.app
```

Leave that PowerShell window open while you learn. Open a browser and visit [http://127.0.0.1:8000](http://127.0.0.1:8000). This address is your own computer, not a public website.

On first launch, the Academy creates `database\academy.db`. It contains local progress, exercise attempts, and emerging mastery evidence. Do not delete this file unless you deliberately want to start over or restore a backup.

## 3. First learning session

1. Select **Courses** and begin with the first unfinished lesson.
2. Follow the onboarding lessons for files, PowerShell, Python, VS Code, and Git in order.
3. Select **Practice** to complete guided, partially guided, and independent exercises.
4. Use one hint at a time. A correct exercise produces evidence; opening or marking a lesson complete does not make you mastered.

The Academy is designed to move from explanation to use, debugging, independent work, and professional application. Treat the independent exercises as honest checks of what you can now do alone.

## 4. Daily workflow: save, close, reopen, continue

Lesson completion and exercise or assessment submissions save automatically. Notes and project reflections save when you use their **Save** button.

To close safely:

1. Close your browser tab if you wish.
2. Return to the PowerShell window running the Academy.
3. Press Ctrl+C once. You should return to a PowerShell prompt.

To continue tomorrow, open PowerShell, change to the Academy folder, run `python -m backend.app`, and reopen `http://127.0.0.1:8000`. The dashboard will read the same `database\academy.db` and continue from stored progress.

## 5. File layout and learner data

```text
offline-data-science-academy/
  backend/       Local application engine
  content/       Lessons, exercises, assessments, datasets, projects, and notebooks
  database/      Your local learner database (academy.db)
  docs/          Learner and technical guides
  frontend/      Local browser interface
  scripts/       Health, backup, and restore utilities
  tests/         Automated developer checks
  workspace/     Learner-created notebook copies, project, and capstone artifacts
    notebooks/   Notebook files created from Academy templates
    projects/    Evidence files arranged by project ID
    capstones/   Evidence files arranged by capstone ID
```

Your personal data is in `database\academy.db`: progress, attempts, mastery evidence, project progress, and notes. Notebook copies are in `workspace\notebooks`; project evidence is in `workspace\projects\<project-id>`; capstone evidence is in `workspace\capstones\<capstone-id>`. Course content is in `content\`. Do not copy progress into `content\`; back up the learner database and workspace instead.

## 6. Back up your learning progress

Close the Academy first, then run this from its root folder:

```powershell
python scripts\backup_learner_data.py --output ".\academy-backups"
```

This creates a dated ZIP backup in `academy-backups\` containing your learner database, notebook copies, and project artifacts in the learner workspace. Copy that ZIP to another drive or secure storage. Back up before updating the Academy, moving to a new computer, or making a major change.

## 7. Restore a backup

New backups also include `workspace\capstones`, where capstone evidence files are stored. Restoring a new backup returns this folder to its saved snapshot and includes existing capstone files in the safety archive. Older backups (formats 1–4) never captured capstones, so restoring them leaves current capstone files untouched. Copy capstone files separately when moving work from an older backup.

Close the Academy. Then run:

```powershell
python scripts\restore_learner_data.py "C:\Users\YourName\Documents\academy-backups\academy-backup-YYYYMMDDTHHMMSSZ.zip"
```

Restore replaces the active learner database and returns `workspace\notebooks` and `workspace\projects` to the selected backup's snapshot. The restore tool first creates a timestamped `academy.pre-restore-*.db` safety copy in `database\` and, when there are existing workspace files, an `academy.pre-restore-workspace-*.zip` safety archive beside `workspace\`. Reopen the Academy, confirm your dashboard progress, and check your expected notebook and project folders. Files created after the selected backup are intentionally removed from the managed workspace folders; recover one from the safety archive if needed.

## 8. Updating the Academy

1. Back up learner data using the command above.
2. Close the running Academy with Ctrl+C.
3. Replace or update application files (`backend`, `content`, `frontend`, `scripts`, and `docs`) using the update package you received.
4. Preserve `database\academy.db` and `workspace\`; they contain your progress, learner notebook copies, and project artifacts.
5. Run `python scripts\academy_health.py`.
6. Start the Academy and check the dashboard.

Database migrations run automatically at startup. If an update has a problem, stop, restore your backup, and keep the failed update files separate while you seek support.

## 9. Offline operation

The local lessons, exercise content, SQLite database, and startup server do not use an internet connection. You may disconnect after installation and continue studying, practicing the current safe Python exercises, and preserving progress.

Some tools taught by the curriculum can require a one-time download: Python, VS Code, Git, Jupyter, and optional packages. Install them while connected, then their local use can continue offline. GitHub and remote Git operations require internet by their nature; local Git does not.

## 10. Jupyter, projects, datasets, and SQL

Ollama is not part of this Academy installation. Use the built-in lessons, progressive hints, practice feedback, notes, and recommendations for support.

Projects, local datasets, and SQL practice are available locally. Jupyter is optional and is not installed by the Academy. To use it when a lesson asks for a notebook:

1. While connected, install it with `python -m pip install jupyter`.
2. In **Resources**, select **Create starter sales notebook**. This creates the copy only once and never overwrites it. If it already exists, open that copy or rename/move it yourself before creating a fresh template.
3. In **Resources**, select **Launch local Jupyter**. It opens a separate Jupyter command window and displays the local URL there. If the button is unavailable, run `python -m jupyter notebook` in the Academy folder.
4. Open the displayed local Jupyter URL in your browser, then open `workspace\notebooks\starter-sales-analysis.ipynb`.
5. Save with Ctrl+S. When finished, close Jupyter with Ctrl+C in its separate Jupyter command window; then close the notebook browser tab.

The Academy asks Jupyter to bind to `127.0.0.1`, so its notebook server is local to this computer. Jupyter still runs learner-authored code with the permissions of the separately installed local tool; keep private files out of notebooks and use the Academy safe runner for constrained practice.

The Academy detects and can launch a local Jupyter executable. Its health check also executes the bundled starter notebook's constrained template validation offline. Jupyter is optional and learner-authored notebooks run with your local Windows account's permissions in Jupyter, not inside the Academy server or its constrained safe runner. Only open notebooks you trust and keep backups of your learner workspace.

For a project, open **Projects**, choose an unlocked project, save its working checklist and reflection, then create the listed required files under `workspace\projects\<project-id>`. For example, the starter project accepts `analysis.md`, `.py`, or `.ipynb` files in `workspace\projects\beginner-sales-analysis`. Enter the filenames (not full paths) in **Submit evidence**, include a finding and limitation in the final reflection, and submit. Reopen the project later to continue; your draft and latest evidence status remain local.

Resources also contains career practice prompts. Use **Save response locally** beneath a prompt to store your answer as a tagged career-practice note. Reopen it from **Notes** to continue editing. This is practice evidence for your own portfolio workflow; it does not certify the answer or replace a human review.

The project sequence is deliberate: submit the guided **Beginner Sales Analysis** first, then the independent **Intermediate SQL Sales Brief** (a `.sql` query and a written brief), then the **Advanced Decision-Ready Analysis** (a reproducible analysis and stakeholder brief). A submitted project proves that the required local evidence exists; it is not automatically a passing analytical review or mastery claim.

### Recording a human project or capstone review

After evidence is submitted, the project or capstone page shows **Human review record** for that exact submission. A peer, mentor, or you as a self-reviewer can record a local review. The reviewer enters a name, self-attests that the review is their own, selects a decision, and scores the five published criteria from 0 to 3 with evidence-based comments: reproducibility, metric correctness, evidence versus interpretation, recommendation boundaries, and communication. The recommendation-boundaries criterion is critical for decision-oriented work.

The saved record includes the submission's manifest digest and is append-only: it cannot be silently changed or deleted through the Academy. A review remains a local, self-attested learning record. It does not certify work, grant a credential, change the submission status, or prove that an analysis is correct. If revisions are requested, create improved evidence files and submit a new project or capstone submission; review history remains attached to the earlier submission.

Keep submitted files unchanged until the review is recorded. Before accepting a review, the Academy checks that the files still match the recorded submission. If a file was edited, renamed, or deleted, restore the exact submitted file or submit the revised evidence again and review that new submission.

## 11. Troubleshooting

| Problem | What to do |
| --- | --- |
| `python` is not recognized | Install Python, select **Add Python to PATH**, then close and reopen PowerShell. `START_ACADEMY.cmd` also tries `py -3`; for manual commands, replace `python` with `py -3` when that is the command Windows recognizes. |
| Cannot find the Academy folder | Use `dir` to list the current folder, then use `cd "full path here"`. You can drag the folder into PowerShell to paste its path. |
| Browser cannot open the page | Confirm the PowerShell window still shows the Academy running. Visit exactly `http://127.0.0.1:8000`, not a web search. |
| Port 8000 is already in use | In a second PowerShell window, run `Get-NetTCPConnection -LocalPort 8000 -State Listen`. Note the displayed `OwningProcess` number, then run `Get-Process -Id NUMBER` to identify it. Close that Academy PowerShell window first. Only if you recognize it as a stale Academy Python process, run `Stop-Process -Id NUMBER`, then start the Academy again. This initial release uses port 8000. |
| Progress appears missing | Stop the app, check `database\academy.db` exists, and restore your newest backup if necessary. Do not create a new blank database over a known-good backup. |
| An exercise will not run | Read the message first. The current safe runner supports basic beginner Python only; imports, file access, packages, and unrestricted code are intentionally unavailable. |
| Jupyter is not found | Install Jupyter separately when you need it. The Academy can still store notebook templates before Jupyter is installed. |
| Backup or restore fails | Check the path and that the archive was made by this Academy. Do not delete the safety-copy database created during restore. |
| Health check fails | Read every reported missing file/error. Confirm you are in the Academy root and that all files from the release are present. Restore the previous version if the failure followed an update. |

## 12. Health and diagnostic check

Run the following after installation, after an update, or whenever startup behaves unexpectedly:

```powershell
python scripts\academy_health.py
```

It verifies required local content, validates curriculum, exercise, assessment, dataset, and project JSON, creates a temporary database, starts a temporary local server, and confirms the dashboard API responds. It does not alter your learner progress database.

For a deeper developer-level verification, run `python -m unittest discover -s tests -v` from the Academy root.

## Learning paths and written AI tools

Choose a learning path above the dashboard, then open Courses for its roadmap.
Data Analytics starts from its own foundations and does not require unrelated
Data Science or engineering work. Shared lessons keep one completion record.
AI Masterclass is released with 24 modules, practical written tools and technical foundations.

Prompt workshop builds text locally. Complete goal, context, inputs, constraints,
output and checks; use the interview/profile/fresh-test/revision fields for a master
prompt. Copy or download the worksheet, or Save to Notes. Saved Notes use existing
learner sync. Failed requests retain a browser draft; retry when connected or
download before leaving. Load a saved workshop record to continue on another copy
after sync. The AI library provides tool choices, supplied scenarios, setup guides
and source review limits. External links need internet and external products have
their own account/access requirements. Core learning needs no paid AI key.

If Cloud sync says upgrade paused, both copies are retained while their curriculum
versions are being updated. The release operator resumes sync only after matching
versions and learner records have been verified.
