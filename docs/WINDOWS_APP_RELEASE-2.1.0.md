# MBANI Academy Windows app — 2.1.0

Windows x64 installer and portable package are built and tested. Linux is next; iOS and Android remain later milestones.

The package reuses the existing course-core-2.1.0 Academy. A small Windows launcher starts the bundled official Python runtime on an available loopback port and opens the existing learning UI in Edge application mode, with a default-browser fallback. Keep the launcher open while learning; closing it stops its own server. No Python installation, terminal command, paid service or network download is required for core app operation. Optional external tools retain their documented requirements.

## Learner data

Application files and learner files are separate. Installation and updates leave the original repository learner unchanged. New installed profiles start local-only. Use the launcher's Restore a progress backup action to import an exported Academy backup; replacement retains a safety copy. Cloud pairing is deliberately excluded from public packages and progress backups. The uninstaller removes only its known installed files and retains the learner folder and unknown user-created files.

## Verification

- Full Academy offline gate passed all 288 tests after the resource/data-root change.
- 13 actual installer/lifecycle checks passed, including all installed hashes, native launch/close, Unicode/spaced learner paths, handled invalid folder, three courses, Notes and reading position, ZIP practice resources, bundled safe Python/SQLite, update persistence, backup/restore, rejection of updates while running, and preservation on uninstall.
- Final portable ZIP CRC and every packaged manifest hash passed. An additional agent separately exercised portable runtime/persistence/restore using disposable data.
- All 31 protected artwork/certificate asset hashes match the existing release record.
- Existing owner app was separately checked as course-core-2.1.0 and synced. No owner learner was used for installation testing.

Generated executables were blocked when test data was placed under protected Documents/OneDrive. Windows Defender Controlled Folder Access events identified the cause. Tests passed in a short disposable per-user folder outside Documents; no security setting or exclusion was changed. NSIS errors are now explicit, and per-file hash verification prevents partial extraction from being mistaken for success.

## Limits

The binaries are unsigned. Tests ran on this Windows PC, not a clean VM or every supported Windows version. Isolated test mode skipped real desktop/Start-menu shortcuts and Installed-app registry registration; those installer commands are implemented but are not claimed as exercised. Manual accessibility remains deferred. Earlier human learner/pedagogy and personal cloud-authentication limits are unchanged.

Build: `python scripts/build_windows_app.py`. Verify: `python scripts/verify_windows_app.py dist/windows/MBANI-Academy-2.1.0-Windows-x64-Setup.exe`. Windows-native build tools and Git are required for building, not using the installed app. Artifacts and private backups remain outside Git. No live cloud deployment was performed as part of packaging.

See WINDOWS_INSTALL.md and WINDOWS_APP_VALIDATION.json for instructions and exact artifact hashes.

Runtime source: https://www.python.org/downloads/release/python-31410/
Installer compiler: https://nsis.sourceforge.io/Download
