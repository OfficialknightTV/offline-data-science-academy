# MBANI Academy for iPhone and iPad

This is the iOS project for Academy 2.4.1, build 3, targeting iOS/iPadOS 16 or later. Its core screens use native UIKit navigation, lists, lesson reading, practice, Notes and Settings, backed by the embedded Academy learning engine. It does not require a web server, account, separate Python installation or a desktop dependency download on the learner's phone.

The interface is built with Xcode 27.1 and the iOS 27.1 SDK. Standard navigation
and controls adopt the system's iOS design; older supported versions use their
own appearance. See `docs/IOS_NATIVE_INTERFACE.md` for the architecture change,
the five reported problems, remaining document/tool web views and data boundaries.

The current build restores the MBANI Learning Studio theme: charcoal surfaces,
silver branding/text, amber accents and the original Home composition, using
native views and Liquid Glass navigation. It defaults to Dark once; later
explicit appearance choices remain available. The delivered file is
`outputs/ios/MBANI-Academy-2.4.1-build3-iOS-arm64-unsigned.ipa`
(21,524,595 bytes; SHA256
`ea592cb0f86c913dbf290768d1b6da5494ed84f5819419fc41a84c328c56e2af`).
All four native tests and twenty packaging checks passed in hosted run
`41802001326` at source `0c3be0a9902b8219d946ad02284940ee43fa7df6`.
Visual review inspected the actual dark Home, Courses, Practice and Workspace
screens. Signing and physical-iPhone checks remain pending.

Historical build 2 is saved as `outputs/ios/obsolete/before-build-3/MBANI-Academy-2.4.1-build2-iOS-arm64-unsigned.ipa`
(21,508,811 bytes; SHA256
`bc6939d60ac3d9976ce9ac111e8ca053e948696c4d59968165e8391f989c0914`).
The full four-test native suite passed in run `41776825577` at `17ae8a1`.
The final selected-answer contrast fix passed a focused practice check in run
`41777860108` at `86f4002`; that is the delivered device binary. The validation
record keeps both source scopes explicit. Phone-install signing remains pending.

Historical build 1: native Mac compilation and both iPhone simulator smoke tests passed in [hosted run 41408857434](https://github.com/OfficialknightTV/offline-data-science-academy/actions/runs/41408857434), using source commit `ad3b524d1dd3e2e51de045086d080c9e768da785`. This earlier build used the shared web interface for its core screens. **Physical iPhone installation and device export checks remain unverified. No Apple signing credentials are configured; there is no device-signed IPA or TestFlight release yet.**

The historical build 1 unsigned physical-iPhone ARM64 Release IPA was compiled and
verified in [hosted run 41754069331](https://github.com/OfficialknightTV/offline-data-science-academy/actions/runs/41754069331)
from source `9149c299a017fe2c5367bbd75d8aed5e29128816`. All 20 staging/packaging
tests passed. The file is `MBANI-Academy-2.4.1-iOS-arm64-unsigned.ipa`
(21,307,569 bytes, SHA256
`387809b496c1eaf9c26ab725cf90a5eb142a68198556605842c84c63202558f7`).
This provides the device binary for later Apple signing; physical-device testing
remains pending.

Build 4 source now replaces the typed MBANI header with image assets exported
from the approved metallic SVG. Its Mac build and simulator validation are
pending. Run `41886452375` could not acquire a hosted Mac runner and ended before
any build/test steps. Retry run `41889217542` targets source
`60ac90c02a342159640b7b168475dafe10e57110` and is awaiting a runner.
Build 3 remains the current validated download.

Every update has a dated entry in the repository `CHANGELOG.md`, included with
new build downloads. Superseded iOS downloads, previews and evidence are kept
under `outputs/ios/obsolete/`, with an `archive-index.json` mapping their paths.
The build 1/2 files were archived under `obsolete/before-build-3/`; their bytes
and historical checksums remain unchanged.

Downloaded IPAs and their `.sha256` files are saved under `outputs/ios/` in the
Academy folder. `docs/IOS_IPA_VALIDATION.json` records the latest delivered
artifact and its tested scope. The complete packaging report is retained beside
each hosted download; build-number filenames distinguish the native interface
from the earlier build.

## Included behaviour

- Bundled lessons, datasets, bounded beginner Python/SQL practice, assessments, Notes and certificate eligibility use the same backend as the desktop Academy.
- Learner records live in the app's private Application Support directory. Reopening or replacing the app with an update retains that directory; deleting the app removes it.
- Native Files/share exports support backups, case bundles, evidence and notebook templates. Certificate pages have a separate document viewer and PDF export.
- Home, Courses, module roadmaps, lesson sections, Practice and its answer editor, Workspace, Notes, search, progress, Settings and catalogue lists use UIKit. Lesson text uses TextKit. Document rendering and advanced project/assessment/workshop forms retain explicit web views; this is not a claim that every advanced tool has been rewritten natively.
- YouTube opens separately in the YouTube app or browser. Video support has native bookmark/watched controls and explains the internet requirement and manual recording boundary. No failing iframe player is created in the native reader.
- Settings can restore an Academy backup up to 12 MiB compressed. The adapter validates it against temporary data first, saves a complete previous backup, then applies the existing restore tool. Settings can export that recovery copy.
- Project/capstone evidence imports accept files up to 1 MB each and preserve existing filenames. Uploads, notebook creation and backup imports enforce an 8 MB total workspace and 2,046-file limit before changing learner files, keeping accepted work within the backup limits.
- Notebook exports are ZIP bundles containing the saved notebook, its CSV, provenance note and extraction instructions. Reopening an existing notebook keeps its saved copy and export link.
- Advanced desktop labs remain available as instructions and exports. VS Code, Git, Jupyter and desktop scientific packages are not installed on iOS. The built-in Python practice remains the Academy's bounded beginner subset.
- Automatic cloud sync is not configured. Transfer records through portable backups; the app does not silently merge separate device records.
- Optional web/video references need internet. External pages open separately from the privileged learning view.

## Build from the repository on a Mac

Install Xcode 27.1 with an iOS simulator platform, Python 3.12 or later, and XcodeGen 2.44.1 or later for the iOS 27 design build. The full Xcode application is required; command-line tools alone are insufficient. These tools are developer requirements, not learner dependencies.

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

### Create an unsigned device IPA

The same manual workflow has an `artifact_type` input. Choose `device-unsigned`
to compile a Release app with the physical `iphoneos` SDK and ARM64 architecture.
For `source_ref`, use the branch name, a tag or a full 40-character commit ID.
The resulting artifact is named `MBANI-Academy-iOS-Device-Unsigned` and contains
`MBANI-Academy-2.4.1-build3-iOS-arm64-unsigned.ipa`, its SHA256/validation report,
resource manifest and source/Xcode version records. The default `simulator`
choice runs the native simulator tests. `native-validation` runs both targets and
exports native screen captures, environment records and certificate evidence.

The workflow changes are on `academy/mbani-learning-experience`. Dispatch that
version explicitly with the GitHub CLI:

```sh
gh workflow run ios-build.yml --ref academy/mbani-learning-experience \
  -f source_ref=academy/mbani-learning-experience -f artifact_type=device-unsigned
```

To reproduce the device package on a Mac after staging and generating the project:

```sh
cd mobile/ios
ACADEMY_UNSIGNED_DEVICE_BUILD=YES xcodebuild \
  -project MBANIAcademy.xcodeproj -scheme MBANIAcademy \
  -sdk iphoneos -configuration Release -destination 'generic/platform=iOS' \
  -derivedDataPath build-device CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO \
  ONLY_ACTIVE_ARCH=NO ARCHS=arm64 build
python3 scripts/package_ipa.py \
  --app build-device/Build/Products/Release-iphoneos/MBANIAcademy.app \
  --output build-device/MBANI-Academy-2.4.1-build3-iOS-arm64-unsigned.ipa \
  --report build-device/ipa-validation.json
```

The packager verifies the iPhoneOS bundle metadata and the architecture/platform
of every Mach-O binary, including embedded Python frameworks. It preserves
executable modes and safe relative symlinks, checks the ZIP CRCs and records the
file's SHA256. An ARM64 simulator binary is rejected even if its plist is edited.

This build has no Apple development/distribution signature or provisioning
profile. Python extension frameworks have the local ad-hoc signatures required
by the runtime build tooling. Before installation, Apple signing must cover the
app and every nested framework with provisioning appropriate to the chosen
device/distribution method. Physical iPhone installation and runtime checks
remain pending. See [Apple's signing workflow](https://help.apple.com/xcode/mac/current/en.lproj/dev60b6fbbc7.html).

## Runtime boundary

Native screens call the local engine through `AcademyNativeRuntime`. Retained
tool WKWebViews load only bundled `academy://localhost` pages. GET assets use a
custom URL-scheme handler; fetch mutations use `WKScriptMessageHandlerWithReply`.
Native code verifies the calling main-frame origin, and the Python adapter
separately validates paths, methods and size limits. All native/tool Python calls
share one serial queue off the UI thread. Learner strings are passed as Python
objects rather than interpolated into interpreter bootstrap code.

The vendor's slice-aware `build/utils.sh` converts Python extension modules to signed frameworks with `.fwork` and `.origin` markers at build time. No runtime package manager or executable downloader is shipped as an app feature.

Before distribution, run on a real device: airplane-mode launch, practice, assessment submission, Notes and restart persistence, Files import/share, backup restore/recovery, complete certificate PDF rendering, external video navigation, VoiceOver, keyboard and rotation. The hosted export check navigates to the creator certificate, opens the native share sheet and inspects the resulting PDF with PDFKit; this does not replace a physical-device check. Review privacy disclosures and Apple educational-code requirements against the built binary. Passing tests does not imply App Store approval.

References: [CPython on iOS](https://docs.python.org/3.13/using/ios.html), [BeeWare support usage](https://github.com/beeware/Python-Apple-support/blob/3.13/USAGE.md), [Apple memberships](https://developer.apple.com/support/compare-memberships/), [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/).
