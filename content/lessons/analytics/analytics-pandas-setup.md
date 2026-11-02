# Python analytics: set up pandas outside the Academy
## Keep the learning app and your analysis environment separate
The Academy uses a small standard-library runtime. Its constrained code box does not install pandas or open arbitrary files. A pandas analysis belongs in a separate project and environment. Reading this setup guide changes nothing on your PC and starts no cloud compute.

## External setup workflow
1. Create an analysis folder outside the Academy, such as Documents/analytics-practice. Copy starter_sales.csv there; keep the original source unchanged.
2. In a terminal opened in that folder, check an installed Python with py -3 --version on Windows or python3 --version on other systems. If none exists, use the official Python installation instructions linked in Resources. Choose a supported version for your selected packages; do not replace the Academy's interpreter.
3. Create an environment with py -3 -m venv .venv on Windows. Install explicitly into it with .venv/Scripts/python.exe -m pip install pandas. On other systems use .venv/bin/python. This download occurs only when you run the command outside the Academy.
4. Save a script named inspect_sales.py and run it with that environment's interpreter. Record the Python and pandas versions, then capture installed versions with python -m pip freeze > requirements-analysis.txt from the chosen environment.

## Worked script
```python
import pandas as pd

sales = pd.read_csv("starter_sales.csv", dtype={"order_id": "string"})
print(sales.shape)
print(sales["revenue"].sum())
print(sales["order_id"].is_unique)
```
Expected values for the supplied unchanged file are shape (6, 7), revenue 997.0 and unique identifiers True. Minor numeric display differences are possible across versions. Check the values, not spacing in the printed table. This script is shown for external use; do not paste imports into the bounded Academy runner.

## Troubleshooting
If FileNotFoundError appears, inspect the current working folder and the CSV name; the source file is not downloaded automatically by a web lesson. If pandas cannot be imported, run the script with the same interpreter used for installation. Avoid mixing a system pip with a different Python. If a corporate or school device restricts installation, follow its approved environment process instead of bypassing it.

## Cloud notebook alternative
You may copy the script and upload the tiny CSV into your own notebook service if you choose. Review its account and runtime requirements first. The Academy does not connect to that account, request an API key or start a notebook. Stop external runtimes after use and retain small outputs locally. A notebook session is not durable storage unless you save the work.

## Your turn
Write a reproducibility note containing the source filename, project folder, interpreter path, package versions, command used and three expected checks. Check yourself: another learner should know which environment to run and how to recognise a wrong file before interpreting a result.

## Sources
pandas read/write tutorial: https://pandas.pydata.org/docs/getting_started/intro_tutorials/02_read_write.html
