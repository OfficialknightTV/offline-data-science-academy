# Using the terminal to navigate a project

## What this is

The terminal lets you give your operating system written instructions. On Windows, **PowerShell** is the terminal used in this course. It is especially useful for running Python, managing environments, Git, and tests.

## Why it matters

Editors are great for writing, but professional data work also needs repeatable commands. A command you understand can be run again tomorrow, on a different project, or by a teammate.

## How to set it up

1. Press the Windows key, type `PowerShell`, and open **Windows PowerShell**.
2. Type `Get-Location` and press Enter. It prints your current folder.
3. Do not run commands you do not understand, especially commands that delete or overwrite files.

## Step-by-step walkthrough

```powershell
cd $HOME\Documents
dir
mkdir data-practice
cd data-practice
```

`cd` changes directory; `dir` lists its contents; `mkdir` creates a folder. Run `cd ..` to go up one folder. You can drag a folder into PowerShell to paste its full path.

## Common mistakes and troubleshooting

- **"Cannot find path"**: use `dir` to check spelling and your current location.
- **Spaces in paths**: wrap the full path in quotes, for example `cd "C:\My Projects"`.
- **Access denied**: work in a folder you own, such as Documents, rather than a protected system folder.

## Guided practice

Create a `data-practice` folder inside Documents. Confirm it exists with `dir`.

## Independent practice

Without copying the commands above, create a folder named `ds-notes`, enter it, and prove you are there.

## No-Tutorial Challenge

You receive a path to a CSV file. Navigate to its parent folder and list the file without opening File Explorer.

## Summary

The terminal is a precise way to locate, create, and run project resources. You will use it throughout the academy.

## Worked example: predict the next location

Suppose the current path is `C:\Practice\shop`. Running `cd ..` moves to `C:\Practice`. Running `dir` lists that folder; it does not change location. Check the prediction with `Get-Location`.

## Check yourself and recap

Before entering a path, predict where it will take you. After running the command, verify the result. A command shown in this lesson belongs in PowerShell; the Academy Python editor runs Python code. The browser never executes these shell examples.
