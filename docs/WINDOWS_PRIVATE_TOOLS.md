# Existing tools first; private tools when needed

Version 2.4.0 searches for existing Python environments, Jupyter/scientific packages, VS Code, Git, Calc and Excel before offering downloads. Review the detected paths and Python package results. Tool locations lets you select another executable or scan a custom folder. The bounded scan reads registered locations, PATH, Conda environment lists and common fixed-drive/project folders; it does not combine libraries from unrelated Python environments.

A complete checked environment is reused unchanged, including its normal user-site packages when applicable. Selected paths are saved for the launcher and Jupyter kernels. Existing Code uses an Academy-owned profile, and the Academy terminal starts without a user PowerShell startup profile that might activate another environment. Existing installs, their settings and global PATH are not overwritten.

Prepare missing tools skips compatible detected tools. An incomplete scientific environment is left unchanged: a compatible detected Python 3.13 can supply a new Academy-owned venv, otherwise the pinned private Python is used. Missing Code/Git/Calc can be downloaded into the selected Academy Tools folder. The private scientific fallback has 113 pinned Windows CPython3.13 wheels and CPU-only PyTorch. Archives and wheels are hash-checked. Downloads are explicit and may be large.

Archive bytes drive a graphical progress bar; configuration uses an activity bar and file installation uses copied-file progress. Percentage-text polling is not the progress display. Details are optional. Cached archives can resume; interrupted scientific installation is repaired in the Academy-owned environment on retry.

All setup-owned pages, messages and custom path dialogs use MBANI dark/silver with the unchanged wordmark. Windows controls its own UAC/SmartScreen appearance. .NET Framework4.8+ and a browser remain system prerequisites; paid Excel and optional Power BI are not downloaded.

Core-only installation retains the pending list. Updates reuse configured paths and private tools. Uninstall retains learner data, unknown files and the downloaded Tools tree. The large fallback is not included in learner backups. Original source vectors and learner records remain protected.

Validation distinguishes actual reuse (existing tools detected and configured with zero downloads), local manager/progress fixtures, Python/Jupyter runtime checks and full fallback downloads. Complete fallback downloads, a clean VM and alternate display scaling remain separate verification.
