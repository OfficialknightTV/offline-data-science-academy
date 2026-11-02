# VS Code: create and run a first project

## What this is

Visual Studio Code (VS Code) is a code editor. It helps you edit files, browse a project, open a terminal, and debug. It does not replace Python; it uses the Python interpreter installed on your computer.

## How to set it up and use it

1. In the installed Windows Academy, open **Learning tools**, choose **Download private tools**, then use **Open private tool** on the VS Code row. This editor copy keeps its settings in the Academy's folder. For source copies or other operating systems, install VS Code yourself when connected. Core Academy learning still works without it.
2. Open VS Code, choose **File → Open Folder**, and choose your `python-practice` folder.
3. In Explorer, click **New File** and name it `first_analysis.py`.
4. Add `print("My data project is ready")` and save with Ctrl+S.
5. Open **Terminal → New Terminal**. It should open in your project folder.
6. Run `python first_analysis.py`. The private editor's terminal uses the Academy's selected learning Python, so open that editor through **Learning tools** rather than an unrelated installed copy.
7. If VS Code offers an interpreter selector, choose the same Python version reported by `python --version`.

## How it fits together

Your operating system runs the terminal; the terminal runs Python; VS Code gives you a convenient place to manage files and use that terminal. Later, a virtual environment will supply project-specific packages.

## Common errors

- **Run button does nothing or uses the wrong Python**: select the interpreter from the status bar, then run again in the terminal.
- **File is not found**: make sure you opened the folder, not only an individual file.
- **Changes did not run**: save the file before executing it.

## Guided practice

Create `notes.py`, add a `print()` statement, and run it in the integrated terminal.

## Independent practice

Create a new project folder, open it in VS Code, and write/run a program that calculates `12 * 8`.

## Summary

VS Code is the workspace; Python is the program runner. Knowing the distinction makes setup issues easier to diagnose.

## Worked example: code, saved file, interpreter, output

```python
units = 12
price = 8
print(units * price)
```

Predict 96 before running it. Change the price to 9, save the file and run the same path again. Expect 108. If it still prints 96, check whether the editor saved the file and whether the terminal command points to that file.

## Independent challenge and recap

Write a script that subtracts fictional refunds of 25 from sales of 200. Verify 175, then change the inputs and predict the new result. The editor changes text; saving updates the file; Python executes that saved file. Use the diagnostic check below.
