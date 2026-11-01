# MBANI Academy — Windows app

Windows is the first installable target. Linux is next; iOS and Android are later milestones. This package is for 64-bit Windows 10/11 and uses .NET Framework 4.8 or newer. Python is bundled privately and does not alter your system Python or PATH.

## Prepare tools during installation

After Welcome, setup checks your learning tools before copying the Academy. The core Python/SQLite runtime is included. The checker lists full external Python, Jupyter Notebook and its kernel, pandas, NumPy, Matplotlib, scikit-learn, PyTorch, a spreadsheet application, VS Code and Git. Power BI is an optional alternative reporting route. Excel or LibreOffice is sufficient; both are not required.

Each row explains its purpose and shows bundled, ready, missing, broken, unverified or optional. **Open website** opens that tool's official HTTPS download/instructions. **Copy setup commands** supplies commands for a separate learning environment. Nothing is downloaded or installed by the scan itself. External installers may request their own permissions; scientific packages and PyTorch can be large downloads.

Install missing tools now, then **Check again**. Use **Choose Python** to select a full external interpreter or virtual environment. All Python packages are checked in that same interpreter; the private embedded runtime and Windows Store aliases do not count as a scientific environment. Jupyter uses the selected interpreter and app-owned kernel configuration when launched by the Academy.

Core prerequisites must be present to proceed. By default the listed full-practical tools must also be ready. If you intentionally defer them, select **Install the core only; leave the listed advanced learning tools pending**. The button then says **Install Academy (N learning tools pending)** and the finish page lists them. This is an explicit core-only choice, not an advanced-readiness claim. Reopen **Learning tools** in the launcher or Start menu to prepare/recheck them. Reopen the Academy after selecting a different interpreter so it uses the saved selection.

If .NET Framework is missing, setup provides Microsoft's official link before attempting to launch its .NET checker. Silent installs also perform the check: `/S` stops with a nonzero result when advanced tools are missing; `/S /COREONLY` explicitly permits and records pending tools. No global PATH changes, paid service, GPU requirement, model-weight download, Docker or Ollama is introduced.

## Install and use

Run `MBANI-Academy-2.2.1-Windows-x64-Setup.exe`. The launcher, learning-tools checker, setup and uninstaller use the silver MBANI symbol on a dark app tile. It installs for your current Windows user without administrator access and creates desktop and Start-menu shortcuts. Open **MBANI Academy**. The small launcher starts the local app and opens the Academy in an Edge application window, or your default browser when Edge is unavailable. Keep the launcher open while learning; closing it stops the local server. Core learning needs no terminal command or separate Python installation.

The installer works offline after download. Written lessons, included datasets, local Python/SQL practice, assessments, notes and projects work locally. Optional videos, cloud access/sync and external services still require connectivity. Jupyter, spreadsheet applications and optional external data/model frameworks remain separate tools; the included runtime does not install them.

## Progress and updates

Installed learner data lives in `%LOCALAPPDATA%\MBANI Academy\Learner`. Application files normally live in `%LOCALAPPDATA%\Programs\MBANI Academy`. Updating or uninstalling the application retains learner data. **Open saved files** shows the learner folder. Your database and managed workspace are never bundled in a distributable installer.

The new installation initially has a separate learner profile. To continue existing progress, export a backup from **Settings** in the original local Academy. In the installed launcher select **Restore a progress backup**, choose the ZIP and confirm the replacement. The restore creates safety copies when existing installed progress is replaced. Original repository data stays untouched. Cloud pairing credentials are deliberately excluded from the installer and from the portable progress backup; the installed profile starts local-only until separately paired.

Close the launcher before updating or uninstalling. Windows **Installed apps → MBANI Academy → Uninstall** removes installed program files and shortcuts. It retains your learner folder. The uninstaller deletes only the installed file list, without recursively removing unknown files.

## Portable alternative

Extract the portable ZIP completely, then open `MBANI Academy.exe`. Its first launch shows the same tool review if no readiness report exists. It uses the same separate learner folder and bundled runtime. Do not launch directly from inside a ZIP viewer. Microsoft .NET Framework's official download page is https://dotnet.microsoft.com/en-us/download/dotnet-framework .

## Build and verification

Run `python scripts/build_windows_app.py` on Windows. The first build downloads the official Python embeddable runtime (verified against its published SHA-256) and the NSIS compiler; later builds reuse the cache. Windows' C# compiler builds the small launcher. The app itself needs no build tools.

The packaging manifest records source revision, included file hashes and third-party download hashes. Build artifacts and isolated installation tests are ignored by Git. No update is pushed to the live website as part of packaging.

Readiness reports contain local tool paths and are stored separately from distributable packages. Imported progress never carries another device's tool selection. Installed executables do not prove licences, successful GUI use or independent learner outcomes.

The installer is not digitally signed. Local lifecycle tests cannot establish compatibility with every clean PC or Windows security policy. The validation record distinguishes checks actually performed from untested operating systems and human review.
