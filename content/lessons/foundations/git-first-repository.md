# Git: save a project history locally

## What this is

Git is version-control software. It records snapshots (commits) of a project so you can understand changes and return to an earlier known-good state. GitHub is a separate online hosting service; you do not need it to learn or use Git locally.

## Setup and first workflow

1. In PowerShell, verify installation: `git --version`.
2. Enter your project folder.
3. Initialize a local repository: `git init`.
4. Inspect changes: `git status`.
5. Stage a file: `git add first_analysis.py`.
6. Make a snapshot: `git commit -m "Add first analysis script"`.
7. Confirm the history: `git log --oneline`.

## Why it matters

Data projects evolve. A clear history lets you distinguish a code change from a data change and supports reproducible, reviewable work.

## Troubleshooting

- **git is not recognized**: install Git for Windows when connected, reopen PowerShell, and retry.
- **Author identity unknown**: configure it once with `git config --global user.name "Your Name"` and `git config --global user.email "you@example.com"`.
- **Nothing to commit**: save your file, then use `git status` to see what Git can detect.

## Guided practice

Change the message printed by `first_analysis.py`, use `git status`, then commit that change with a meaningful message.

## Independent practice

Start a fresh folder, create a single Python file, and make two meaningful commits without referring to the command list.

## Summary

Git works offline and captures intentional project history. `status` is your safest first command whenever you are unsure.

## Worked example: inspect what you will save

After changing `first_analysis.py`, run `git diff` to read the unstaged changes. Run `git add first_analysis.py`, then `git diff --staged` to inspect the version selected for the next commit. If you edit the file again, that newer edit stays unstaged until you intentionally add it.

## Independent challenge and recap

In a new practice repository, make one change, stage it and inspect the staged difference. Make a second edit and compare `git diff` with `git diff --staged`. Explain which version a commit would contain before you commit it. Keep credentials and private learner data out of repositories. Git records selected history; backups and cloud hosting serve additional purposes.
