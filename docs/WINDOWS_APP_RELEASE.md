# MBANI Academy Windows app — 2.3.0

Setup now downloads and configures private learning dependencies instead of requiring users to install scientific packages and desktop tools into their existing environments. Folder selection comes before preparation. **Download private tools** installs a full official NuGet Python, an isolated scientific environment, Jupyter and the supplied scientific packages, plus portable VS Code, MinGit and LibreOffice Calc under the selected application's `Tools` directory.

Archives use publisher-pinned SHA-256 hashes and resumable downloads. The scientific lock pins all 113 Windows CPython 3.13 wheels, including CPU-only PyTorch. Separate configuration/cache paths, portable profiles, exact interpreter/kernel selection and child-only Git/Python settings keep these tools separate from existing installations. Cancelling stops owned setup subprocesses; retries reuse downloads and repair interrupted package installation. Windows/.NET/browser checks and the explicit offline core-only route remain available.

The setup design now uses the unchanged silver MBANI wordmark and app symbol, a neutral dark banner/sidebar, warm light content and the Academy amber accent. High-resolution native bitmaps use aspect-preserving scaling. The learning-tools and download-progress windows use the same wordmark header. The original vectors and all 31 protected artwork/certificate files remain unchanged.

## Verification and limits

The validation record separates actual installation/lifecycle tests, native window/icon checks, managed-installer local fixtures, scientific dependency resolution and real Python runtime/venv execution. A single-process Academy test run encountered one host MemoryError; the full suite was rerun sequentially in fresh module processes. The exact outcome is recorded in `WINDOWS_APP_VALIDATION.json`.

The large desktop/scientific downloads were not completed on this connection. Official metadata, hashes and a complete compatible dependency graph were checked, and the actual private Python runtime and venv ran successfully; those checks do not prove successful installation or GUI use of every downloaded tool. Full online dependency installation on a clean Windows machine remains outstanding. The binaries remain unsigned, and no cloud deployment, global software installation or owner learner-data modification was performed.

See `WINDOWS_INSTALL.md`, `WINDOWS_PRIVATE_TOOLS.md`, `PRIVATE_TOOLS_ARCHIVE_VALIDATION.json` and the validation JSON records. Build with `python scripts/build_windows_app.py`. Setup, icon and lifecycle checks use disposable local profiles. Linux, iOS and Android remain later milestones.
