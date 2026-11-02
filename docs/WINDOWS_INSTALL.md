# MBANI Academy — Windows app 2.4.1

Run `MBANI-Academy-2.4.1-Windows-x64-Setup.exe` on 64-bit Windows 10/11. The first app-owned window and subsequent setup pages use MBANI dark and silver, including its original wordmark. Windows-controlled security prompts such as SmartScreen and UAC retain Windows' appearance.

## Install on C:

On the folder page, choose **Use C:\MBANI Academy**, or type another full path such as `C:\Apps\MBANI Academy`. Bare `C:\`, `C://` and `C:` choices become `C:\MBANI Academy`; files are not placed directly in the drive root. Setup checks write access before scanning dependencies. If Windows denies access, select a folder writable by your current Windows user or ask its owner for access. Setup does not change folder permissions or elevate the whole installer automatically. Learner storage and registration remain per user.

## Detect and connect existing tools first

Choose an installation folder and select **Find tools**. Setup checks PATH, registered installations, Python/Conda environments and common tool/project folders on fixed drives. It probes the selected Python's actual packages and shows the detected executable paths. The search is bounded; **Tool locations → Scan another folder** covers custom locations. Choose another Python from the environment dropdown or locate an executable manually.

Compatible existing Python, Jupyter/scientific packages, VS Code, Git, Calc or Excel are reused. The chosen paths are saved for the Academy. All scientific packages stay associated with one selected interpreter; unrelated environments are not combined. Existing external Python keeps its normal user-package behavior when that was checked. Private Python stays isolated.

The Academy writes only its own configuration/profile folders. Reused VS Code uses an Academy profile and a terminal without a user startup profile that might activate a different Python. Existing app settings, Python packages and global PATH are not changed. The Git prompt and Jupyter kernels use the selected locations.

## Prepare what is missing

Choose **Prepare missing tools** only when needed. Existing compatible tools are skipped. If a scientific environment is incomplete, packages are installed in an Academy-owned environment rather than modifying the detected one. A compatible Python 3.13 can supply the base; another Python ABI uses the pinned private runtime fallback. Missing editor/Git/spreadsheet tools can be downloaded privately.

The window shows a byte-based progress bar while downloading archives and an activity bar during configuration. Core installation uses a file-copy progress bar. Details are optional; repeated percentage lines are not used as the progress display. Downloads require internet and disk space. Hash-checked caches support retry; cancelling stops owned download/configuration processes.

For offline core learning, explicitly choose **Install the core only**. Missing tools remain listed. Silent `/S /COREONLY` discovers/configures existing tools without downloading; `/S /DOWNLOADTOOLS` can prepare missing tools. Bare `/S` refuses missing full-practical requirements. .NET Framework 4.8+ and a browser remain system prerequisites, with official links when missing.

## Use and preserve your work

Open MBANI Academy from the desktop or Start menu and keep its launcher open while learning. **Learning tools** rechecks paths and opens the chosen editor, spreadsheet application or Git prompt. Reopen the Academy after changing interpreters.

Learner records live in `%LOCALAPPDATA%\MBANI Academy\Learner`. The default app folder is `%LOCALAPPDATA%\Programs\MBANI Academy`. Updates preserve progress. Restore an exported Settings backup from the launcher; replacement retains a safety copy. No learner database or cloud credentials are shipped in distributable packages.

Uninstall removes known app files and shortcuts, while retaining learner data, unknown files and the private `Tools` tree. Portable users must extract the whole ZIP before opening the launcher. Build with `python scripts/build_windows_app.py`.

The installer remains unsigned. Validation records distinguish actual reuse/installation checks from full large-download and clean-machine testing. Linux and mobile releases remain separate work.
