# MBANI Academy — Windows app 2.3.0

Run `MBANI-Academy-2.3.0-Windows-x64-Setup.exe` on 64-bit Windows 10/11. Setup uses the original silver MBANI wordmark and app icon. It installs for the current user and retains learner progress across updates and uninstall.

## Prepare a private learning environment

Choose the application folder, then review Learning tools. **Download private tools** downloads and configures a full Python runtime, an isolated scientific environment, Jupyter, pandas, NumPy, Matplotlib, scikit-learn, CPU-only PyTorch, portable VS Code, MinGit and LibreOffice Calc. These live in the selected application's `Tools` folder, with their own settings and caches. The Academy's core Python remains separate.

The progress window shows the exact destination and configuration results. Downloads need internet and several GB of free space. Publisher archive hashes and 113 pinned scientific wheel hashes are checked. Cancel keeps cached downloads for retry. Setup rechecks the actual imports and tools before a full-practical installation can continue. It does not install packages into a system Python or change global PATH/Git settings.

Windows, .NET Framework 4.8+ and a browser are system prerequisites; missing prerequisites have official links. Power BI is optional and is not automatically installed. Paid Excel, a GPU, CUDA, model downloads and paid API keys are unnecessary for the supplied route.

For an offline core installation, explicitly choose **Install the core only; leave the listed advanced learning tools pending**. The pending list stays visible. Silent `/S /DOWNLOADTOOLS` prepares private dependencies; `/S /COREONLY` installs the core without downloading them. Bare `/S` refuses incomplete practical readiness.

## Open the Academy and tools

Open MBANI Academy from the desktop or Start menu. Keep its small launcher open while learning; closing it stops the local core server. Edge opens a local app window when available, otherwise the default browser opens. Core lessons, included datasets, safe Python/SQL exercises, notes and assessments work locally.

Open **Learning tools** from the launcher or Start menu to retry downloads or recheck. **Open private tool** opens VS Code, Calc or a private Git command prompt. Jupyter uses the exact scientific Python and private matching kernels. Reopen the Academy after changing its selected environment. Explicitly choosing an existing interpreter is an advanced alternative; the default uses the private environment.

VS Code has its own portable data/settings. Calc opens through its portable wrapper. Git, Jupyter, IPython and Matplotlib receive private configuration paths only in their child processes. Other installed apps retain their existing configurations.

## Learner records, updates and uninstall

Learner records live separately in `%LOCALAPPDATA%\MBANI Academy\Learner`; the default application folder is `%LOCALAPPDATA%\Programs\MBANI Academy`. Updating reuses downloaded tools. Close the launcher before installing or uninstalling.

To continue an older Academy profile, export a backup from its Settings, then choose **Restore a progress backup** in the installed launcher. Existing installed progress receives a safety copy before replacement. No learner data, device credentials or cloud pairing are bundled in the installer. Pair cloud access separately if required.

Uninstall removes known Academy program files and shortcuts while retaining learner data, unknown files and the downloaded `Tools` tree. The large private dependencies are not included in learner backups.

## Portable alternative and build

Extract `MBANI-Academy-2.3.0-Windows-x64-Portable.zip` completely before opening `MBANI Academy.exe`. Its first launch offers the same dependency preparation. The portable core also requires .NET Framework and a browser.

Build with `python scripts/build_windows_app.py`. Committed icon/setup exports are used directly; regenerating them is an optional development step. Build caches, private data and distributable archives are ignored by Git. The installer is unsigned. Validation on this PC does not establish a complete online dependency installation on a clean machine. Linux is next; iOS and Android remain later milestones.

See `WINDOWS_PRIVATE_TOOLS.md`, `WINDOWS_APP_VALIDATION.json` and `PRIVATE_TOOLS_ARCHIVE_VALIDATION.json` for the exact isolation behavior, verification and limits.
