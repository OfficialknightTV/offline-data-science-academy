# MBANI Academy Windows setup — 2.4.1

Version 2.4.1 adds a one-click C:\MBANI Academy destination and a write-access check before dependency discovery. Bare drive destinations are converted to a dedicated app folder, while custom subfolders and per-user learner storage are preserved.

The previous setup checked only private locations and displayed light/amber installation pages. Version 2.4.0 discovers existing Python environments and applications first, records selected executable paths and configures the Academy to use them. Downloads are a fallback for missing tools. The first normal setup window, folder selection, dependency review, notifications and custom path browsers now share a charcoal/silver MBANI theme with the unchanged wordmark.

Discovery reads PATH, PEP514/App Paths/uninstall registrations, Conda environment lists, project environments and common fixed-drive folders. It is bounded by time, depth and directory/candidate budgets; the UI reports a limited search and supports extra search folders. Discovery does not launch arbitrary environment-manager aliases or install software. Compatibility probes check one interpreter's actual imports and simple scientific calculations.

A complete existing scientific environment is used unchanged, including checked user-site packages. Otherwise setup creates an Academy-owned fallback environment; it does not pip-install into the detected environment. Reused editor/spreadsheet/Git binaries remain in place. Academy-owned Code profiles and child-only environment settings preserve existing applications' configuration. Selected paths and origin are saved for reopening.

A custom managed setup host is the normal interactive UI; NSIS runs silently for file installation and shell registration. All app-owned dialogs use the same dark/silver theme. Windows-owned UAC/SmartScreen prompts cannot be themed by the application. The .NET prerequisite fallback is separate from the normal managed UI. Frozen source artwork remains unchanged.

Archive transfers drive a real byte progress bar. Configuration uses an indeterminate activity bar; file-copy progress uses actual copied-file counts. Detailed text is optional, and percentage-line polling is removed. No simulated elapsed-time completion percentage is used.

See WINDOWS_APP_VALIDATION.json, the setup/discovery/theme/manager reports and owned-window previews for exact evidence. Prior Academy baseline was 316 passing tests; focused runtime tests cover external user-site retention and private isolation. Large fallback downloads and clean-machine/platform coverage are stated separately. No cloud deployment, global package installation or learner-data replacement is part of this release.
