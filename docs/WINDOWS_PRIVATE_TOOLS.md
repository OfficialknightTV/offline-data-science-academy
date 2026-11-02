# Private learning tools in Windows setup

Version 2.3.0 can download and configure the Academy's learning dependencies in `<selected installation folder>\Tools`. Select the installation folder first. In the MBANI learning-tools page choose **Download private tools**. The progress window shows the exact destination, download progress and configuration results. When it finishes, setup rechecks the environment before permitting a full-practical installation.

This prepares a full official NuGet CPython runtime, a separate scientific virtual environment, Jupyter Notebook and its kernel, pandas, NumPy, Matplotlib, scikit-learn and CPU-only PyTorch. It also downloads portable VS Code, MinGit and LibreOffice Calc. No separate Python installer, administrator access, global PATH edits or installations into another Python environment are used.

The scientific lock contains 113 version/hash-pinned Windows CPython 3.13 wheels. Archives are also pinned to publisher SHA-256 hashes and exact sizes. Downloads use HTTPS, validate hashes before extraction and retain partial archive downloads for retry. Pip uses a private cache; interrupted scientific installation records force package repair on retry. Setup does not report ready until real imports, a small CPU tensor calculation and `pip check` succeed.

## Isolation and use

- `Tools\science` is the scientific virtual environment. Jupyter and its kernels use that exact interpreter. User site packages and inherited Python hooks are excluded.
- `Tools\config`, `Tools\data` and `Tools\runtime` contain private Jupyter, IPython, Matplotlib and Git configuration/state. Child processes receive private settings; the parent's environment is unchanged.
- Portable VS Code uses its own `data` folder. Its Python interpreter, Git executable and integrated-terminal environment point to the private tools. Existing portable settings are preserved through a backup before managed keys are merged.
- **Open private tool** in Learning tools opens VS Code, the Calc portable wrapper, or a Windows command prompt with private Git. Git config/environment cannot redirect these commands into a system-configured repository through inherited Git variables.
- The installed launcher connects the Academy backend to this environment. An unprepared private environment remains unavailable instead of falling back to a random system Jupyter. Advanced users may explicitly select an existing interpreter; that choice is labelled and saved separately.

Windows and .NET Framework 4.8+, plus an installed browser, remain system prerequisites. They are checked separately and have official links. Power BI and paid Microsoft Excel are not downloaded. LibreOffice Calc supplies the spreadsheet route, and no GPU, CUDA, paid API key or model-weight download is required.

## Connectivity, retry and removal

The small setup file includes the core runtime, rather than the large external tool downloads. Preparing the full environment needs internet and several GB of free space. Keep the progress window open; **Cancel download** stops owned setup processes while retaining cached downloads. Retry **Download private tools** in the same folder to continue. Unknown pre-existing tool directories and learner files are not silently replaced.

For an offline core installation, deliberately choose **Install the core only**; the missing learning tools remain listed. Silent installations download only when explicitly invoked with `/S /DOWNLOADTOOLS`. `/S /COREONLY` permits pending tools without downloading. Bare `/S` refuses incomplete practical readiness.

Updates reuse the private tools. Uninstall removes known Academy application files and shortcuts, while retaining learner data and the downloaded `Tools` tree. Learner backups do not include these large dependencies. Existing extraction receipts identify cached packages; reuse checks the expected executable rather than hashing every extracted supporting DLL. A runtime/import failure remains visible and requires repair rather than being called ready.

Exact archive sources/versions are in `desktop/private-tools.json`; scientific sources and dependency-resolution evidence are in `desktop/science-lock.json`. Full online installation on a clean PC remains a separate verification from metadata resolution, local fixture tests and a core-only installation.
