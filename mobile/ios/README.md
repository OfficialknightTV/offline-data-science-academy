# MBANI Academy for iPhone and iPad

This is the native iOS project for Academy 2.4.1, build 1, targeting iOS/iPadOS 16 or later. It embeds the existing Academy backend and learning interface. It does not require a web server, account, separate Python installation or a desktop dependency download on the learner's phone.

Current status: native Mac compilation and both iPhone simulator smoke tests passed in [hosted run 41408857434](https://github.com/OfficialknightTV/offline-data-science-academy/actions/runs/41408857434), using source commit `ad3b524d1dd3e2e51de045086d080c9e768da785`. Tests opened the dashboard, courses and practice, reopened the app, then navigated to the creator certificate and opened its native PDF share sheet. PDFKit and local visual review confirmed one complete upright portrait page with the expected text. **Physical iPhone installation and device export checks remain unverified. No Apple signing credentials are configured; there is no device-signed IPA or TestFlight release yet.**

## Included behaviour

- Bundled lessons, datasets, bounded beginner Python/SQL practice, assessments, Notes and certificate eligibility use the same backend as the desktop Academy.
- Learner records live in the app's private Application Support directory. Reopening or replacing the app with an update retains that directory; deleting the app removes it.
- Native Files/share exports support backups, case bundles, evidence and notebook templates. Certificate pages have a separate document viewer and PDF export.
- Settings can restore an Academy backup up to 12 MiB compressed. The adapter validates it against temporary data first, saves a complete previous backup, then applies the existing restore tool. Settings can export that recovery copy.
- Project/capstone evidence imports accept files up to 1 MB each and preserve existing filenames. Uploads, notebook creation and backup imports enforce an 8 MB total workspace and 2,046-file limit before changing learner files, keeping accepted work within the backup limits.
- Notebook exports are ZIP bundles containing the saved notebook, its CSV, provenance note and extraction instructions. Reopening an existing notebook keeps its saved copy and export link.
- Advanced desktop labs remain available as instructions and exports. VS Code, Git, Jupyter and desktop scientific packages are not installed on iOS. The built-in Python practice remains the Academy's bounded beginner subset.
- Automatic cloud sync is not configured. Transfer records through portable backups; the app does not silently merge separate device records.
- Optional web/video references need internet. External pages open separately from the privileged learning view.

## Build from the repository on a Mac

Install full Xcode with an iOS simulator platform, Python 3.12 or later, and XcodeGen 2.44.1 or later. The full Xcode application is required; command-line tools alone are insufficient. These tools are developer requirements, not learner dependencies.

From the repository root:

```sh
python3 mobile/ios/scripts/prepare.py --download-runtime
cd mobile/ios
xcodegen generate
open MBANIAcademy.xcodeproj
```

Preparation verifies the pinned official BeeWare Python archive before extraction. It stages an explicit allowlist of app code/content, excluding learner databases, workspace files, credentials and caches. The runtime is Python 3.13.18 from BeeWare release `3.13-b18`; its download URL, size and SHA256 are in `requirements-runtime.json`.

For a simulator build:

```sh
xcodebuild -project MBANIAcademy.xcodeproj -scheme MBANIAcademy \
  -sdk iphonesimulator -configuration Debug \
  -destination 'generic/platform=iOS Simulator' \
  -derivedDataPath build CODE_SIGNING_ALLOWED=NO ARCHS="$(uname -m)" build
```

Select an installed iPhone simulator in Xcode and run the `MBANIAcademy` scheme's tests. The UI smoke opens the dashboard, course catalogue and practice view, then reopens the app. Confirm the Python runtime loads `_sqlite3` and the other transformed extension frameworks; host-side tests cannot establish this.

For a physical iPhone, choose an Apple development team under Signing & Capabilities, adjust the bundle identifier if necessary, select the connected device and run. TestFlight/App Store distribution needs appropriate Apple Developer signing and review. No account secrets or provisioning profiles are stored in this project.

## Build from the saved build kit

The ZIP build kit already contains `mobile/ios/Generated/app`, assets and the verified runtime. Extract it on the Mac, enter `mobile/ios`, and run `xcodegen generate` followed by the Xcode steps above. It does not need Git or another runtime download. Do not rerun repository preparation from the kit: the kit is a staged build input, not a complete Git checkout.

## Hosted Mac build

`.github/workflows/ios-build.yml` is enabled as a manual workflow on the default branch. It generates the project, builds a simulator app, runs the native UI smoke, and uploads the simulator ZIP, resource manifest and test result. The default `source_ref` is `academy/mbani-learning-experience`; choose a different known branch, tag or commit when required. The hosted build was explicitly approved and run. A private repository's macOS runners consume Actions minutes and may incur charges according to its billing settings. The simulator ZIP cannot be installed on an iPhone and does not replace device signing.

## Runtime boundary

The main WKWebView loads only bundled `academy://localhost` pages. GET assets use a custom URL-scheme handler. Fetch mutations use `WKScriptMessageHandlerWithReply`, avoiding custom-scheme POST body limitations. Native code verifies the calling main-frame origin, and the Python adapter separately validates paths, methods and size limits. All Python calls are serialized off the UI thread. Learner strings are passed as Python objects rather than interpolated into interpreter bootstrap code.

The vendor's slice-aware `build/utils.sh` converts Python extension modules to signed frameworks with `.fwork` and `.origin` markers at build time. No runtime package manager or executable downloader is shipped as an app feature.

Before distribution, run on a real device: airplane-mode launch, practice, assessment submission, Notes and restart persistence, Files import/share, backup restore/recovery, complete certificate PDF rendering, external video navigation, VoiceOver, keyboard and rotation. The hosted export check navigates to the creator certificate, opens the native share sheet and inspects the resulting PDF with PDFKit; this does not replace a physical-device check. Review privacy disclosures and Apple educational-code requirements against the built binary. Passing tests does not imply App Store approval.

References: [CPython on iOS](https://docs.python.org/3.13/using/ios.html), [BeeWare support usage](https://github.com/beeware/Python-Apple-support/blob/3.13/USAGE.md), [Apple memberships](https://developer.apple.com/support/compare-memberships/), [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/).
