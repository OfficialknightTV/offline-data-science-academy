# MBANI Academy Windows app — 2.2.0

The Windows installer now reviews learning dependencies before installing the Academy. It checks 15 bundled, core, external and optional tool entries; explains their purpose; offers official HTTPS links, separate-environment setup commands and a recheck action. Full-practical setup is the default and will not continue with missing required tools. Users can explicitly choose core-only; the finish page and saved report retain the pending tools. Silent callers must use /COREONLY to permit those omissions.

Microsoft .NET Framework is checked before starting its .NET helper. The installer also enforces 64-bit Windows10 or newer and verifies browser availability. Scientific packages are imported in one selected full external Python, excluding Store aliases and the private embedded runtime. Checks distinguish missing packages from broken imports. Reopening retains the selected interpreter, while repair commands reuse an existing managed environment. Website buttons retain each tool's correct link after table sorting.

The Academy's Jupyter launch now uses that selected Python, with private matching mbani-academy/python3 kernels. This handles existing notebook kernel metadata without changing global kernels. Generated starter notebooks stage their documented CSV and provenance file under their own learner folder, so split application/learner storage remains usable. Existing learner files are never overwritten silently.

## Verification

- 313 tests passed in the full Academy offline gate.
- 12 interactive wizard checks passed: mandatory upfront review, default full-setup blocking, explicit core-only continuation, rechecking, saved/missing interpreter choices, embedded-runtime exclusion, pending tools at Finish, and test-mode uninstall.
- 15 installer/lifecycle checks passed, including source hashes, all three courses, native startup/close, scientific-interpreter handoff, Notes/reading position, practice ZIPs, safe Python/SQLite, update persistence, backup/restore and uninstall preservation.
- 14 checker decision tests passed, plus the focused Python probe and Jupyter cases included in the full suite.
- Portable ZIP CRC and every manifest file hash passed. All 31 protected artwork/certificate hashes remain unchanged.

Checks used disposable profiles outside protected Documents/OneDrive. No global dependency installs, PATH changes, owner-profile edits, cloud deployment or Windows security changes were performed. Dependencies are installed by users from the supplied official sources; downloads may require connectivity and substantial disk space.

## Limits

Unsigned Windows build, tested on the existing PC rather than a clean VM. Test mode skips real shell registration and shortcuts. Actual Notebook GUI/kernel startup and scientific-package installation were not performed during this run. Tool/executable detection does not establish licences, GUI proficiency or learning outcomes. Existing human-review limits and deferred manual accessibility remain unchanged. Linux is next; iOS and Android remain later milestones.

See WINDOWS_INSTALL.md and WINDOWS_APP_VALIDATION.json for usage, hashes and exact checks. Build with python scripts/build_windows_app.py. Validate using scripts/verify_dependency_setup.py and scripts/verify_windows_app.py against the built setup executable.
