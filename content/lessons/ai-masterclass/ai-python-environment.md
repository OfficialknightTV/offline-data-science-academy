# Set up substantial practical work outside the Academy

## What runs where
The Academy's small Python and SQL exercises use bounded existing runners. They are not a full notebook environment and do not install packages, download models or train neural networks. Use a separate external project for pandas, scikit-learn or PyTorch. You can study every worked example and complete the written checks without installing them.

An external Python environment contains an interpreter and packages. An editor is the place you write files; a terminal runs commands; a notebook combines code cells and output. A virtual environment keeps one project's packages separate from other projects. It does not provide a separate computer or unlimited memory. Record the Python version and platform, especially when a package is unavailable for a newly released interpreter.

## Setup workflow on Windows
1. Check whether Python is already installed using `py --version` or `python --version` in an external terminal. Use the command that actually works on your machine.
2. If missing, use the official Python installation instructions linked in the setup guide. Check package compatibility before choosing a version. Do not reinstall a working Academy interpreter unnecessarily.
3. Create a new practice folder outside the Academy's source and learner data. Open the terminal in that folder.
4. Create a virtual environment: `py -m venv .venv`. If your system uses `python`, substitute that command.
5. Use the environment interpreter directly: `.venv\Scripts\python.exe --version`. Activation is optional; using the explicit path avoids PowerShell activation-policy confusion.
6. Run the verification script below before adding packages. Install only the external packages a chosen exercise needs, following current official documentation.

On macOS/Linux the usual interpreter is `python3`, and the environment interpreter is `.venv/bin/python`. Do not copy Windows paths unchanged. The setup guide includes these alternatives. The Academy does not execute any of these terminal commands for you.

## Worked verification: a deterministic script
Save this as `verify_environment.py` in the external practice folder:

```
values = [2, 4, 6]
total = sum(values)
mean = total / len(values)
print(total)
print(mean)
```

Expected output is two lines: `12` and `4.0`. Run it with the environment interpreter. If the command cannot find the file, inspect the current folder and filename. If Python opens an interactive prompt instead, you may have omitted the filename. Keep the actual command, output and any error in a setup record.

## Reading a tiny local data file
Create `sample.csv` containing:

```
item,units
A,2
B,4
C,6
```

External standard-library example:

```
import csv
from pathlib import Path
path = Path(__file__).with_name("sample.csv")
with path.open(newline="", encoding="utf-8") as stream:
    rows = list(csv.DictReader(stream))
print(sum(int(row["units"]) for row in rows))
```

Expected output is `12`. The path is relative to the script's location rather than an unexplained machine-specific absolute path. `int` converts CSV strings to numbers; omitting conversion can produce an error or incorrect string operations. A missing column should be investigated rather than silently treated as zero.

## Add packages and keep a record
For an external pandas exercise, the environment command is `.venv\Scripts\python.exe -m pip install pandas` on Windows. This downloads packages and needs connectivity; check current compatibility and available disk space. A later ML example may need scikit-learn. Deep-learning frameworks can be large; use the current official installation selector and suitable hardware instead of blindly installing a GPU build.

Record package versions with the environment's `python -m pip freeze` into a requirements file, and record the Python version separately. Preserve the raw data, script/notebook, output and a README explaining how to rerun. A random seed can help repeat an experiment but does not guarantee identical results across all hardware and software versions.

## Troubleshooting common failures
'Python not found' means the launcher/path needs checking. 'No module named pandas' often means you installed into a different interpreter. A package-build error may indicate an unsupported Python version or missing wheel; check the official support matrix before adding system compilers. A notebook may use a different kernel from the terminal. Restart and run all notebook cells in order to expose hidden state. Never solve a permission problem by running every command as administrator without understanding its need.

## Your turn
Write a setup plan with prerequisites, interpreter command, disposable folder, verification outputs, package choice, version record and three troubleshooting steps. Use the supplied script to predict results even if you do not install anything. Then complete the shared Python foundations in this module: values, conditions, loops, functions and debugging. Save your setup record in Notes; do not store credentials there.

## References
Official Python virtual-environment documentation and official pandas/scikit-learn installation pages are in the research register and setup guides. The verification scripts and CSV are original MBANI examples.

## Source register and next practice

- Python Software Foundation: https://docs.python.org/3/tutorial/venv.html
- pandas project: https://pandas.pydata.org/docs/getting_started/intro_tutorials/02_read_write.html

Reviewed 31 October 2026. See the AI research register for accessible supporting material and review limits. Use Prompt workshop, scenarios and external setup guides from the Academy navigation. These pages contain written teaching and do not start video playback or external AI calls.
