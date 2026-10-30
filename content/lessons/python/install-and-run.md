# Install and run Python on Windows

## What this is

Python is the programming language used for most beginner data work. The **interpreter** reads and runs Python code. A `.py` file is a saved Python program.

## Why Data Scientists use it

Python combines readable code with libraries for data cleaning, visualization, statistics, machine learning, and automation. It is not the best choice for every task—SQL is usually better for querying data already in a database.

## How to set it up

1. Open PowerShell.
2. Run `python --version`.
3. If it prints a version such as `Python 3.14.5`, Python is ready. If PowerShell says it cannot find Python, install Python from the official Python installer when you have connectivity, then reopen PowerShell and repeat the check.
4. Create a folder such as `Documents\python-practice` and enter it with `cd`.

## First successful use

Create a file called `hello_data.py` with this content:

```python
dataset_name = "sales"
print(f"Ready to explore {dataset_name} data")
```

Then run it from its folder:

```powershell
python hello_data.py
```

For a quick experiment, type `python` alone. The `>>>` prompt is the interactive interpreter. Type `exit()` to leave it.

## Troubleshooting

- **python is not recognized**: close and reopen PowerShell after installation; if needed, use the Windows `py --version` launcher.
- **can't open file**: run `dir` and confirm the filename and folder.
- **SyntaxError**: read the caret (`^`) location and check the line above it for a missing quote, bracket, or colon.

## Guided practice

Change `dataset_name` to `weather`, save the file, and run it again.

## Independent practice

Make a new script that stores a city name and a temperature, then prints one meaningful sentence.

## Practical assessment

Starting from PowerShell, create, save, run, and modify a Python program without using the lesson commands as a script.

## Summary

You can verify Python, run a saved script, experiment in the interpreter, and use error messages as clues.
