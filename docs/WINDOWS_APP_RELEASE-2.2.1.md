# MBANI Academy Windows app — 2.2.1

Windows previously showed generic executable and setup icons. The launcher, learning-tools checker, installer and uninstaller now embed the same MBANI app icon. Native windows also set their window icon explicitly. Shortcuts and the Installed apps entry inherit the icon from their target executable.

The icon uses the existing locked silver MBANI symbol, proportionately rendered with clear space on a neutral dark rounded square. The source SVG and all 31 protected artwork/certificate files remain unchanged. Ten 32-bit ICO resolutions cover 16–256 pixels, and a 1024-pixel PNG plus a provenance/hash manifest are included in `desktop/assets/`. Normal builds use these committed exports without installing graphics tools. `scripts/build_windows_icon.cjs` is the optional development-only export step.

The upfront dependency review from 2.2.0 remains in place: 15 tool entries, official links, a selected external Python, rechecking, default full-practical blocking and an explicit core-only choice. Private learner storage, backup/restore and uninstall preservation also remain unchanged. This revision does not change the Academy backend or curriculum.

## Verification

- All 10 icon checks passed: all ten exact image resources in each executable, matching live native window icons, protected source, isolated installation and learner data preservation.
- All 15 installer/lifecycle checks passed again against the 2.2.1 executable, including actual install, native startup/close, update persistence, backup/restore and uninstall preservation.
- Portable ZIP CRC and all 472 payload-file hashes passed.
- All 31 protected artwork/certificate hashes passed; the original SVG also matches `BRAND_LOCK.json`.
- The 313-test offline gate, 12 wizard checks and 14 checker decision cases passed for 2.2.0. They were not repeated for this icon-only revision; their exact evidence is retained in `WINDOWS_APP_VALIDATION-2.2.0.json`.
- The separate native icon check records actual executable resources and live window icons in `WINDOWS_ICON_VALIDATION.json`.

Checks use disposable local profiles. They do not install external dependencies, open the browser, alter the owner profile or change Windows security settings. This remains an unsigned build tested on the existing PC. A clean VM, alternate display scaling, real shortcut registration/shell cache and actual Jupyter GUI startup remain outside this run. Linux, iOS and Android are not included.

See `WINDOWS_INSTALL.md`, `WINDOWS_APP_VALIDATION.json` and `desktop/assets/README.md`. Build with `python scripts/build_windows_app.py`; validate with `scripts/verify_windows_app.py` and `scripts/verify_windows_icon.py --setup <installer>`.
