# Academy build changelog

## [iOS 2.4.1 build 4] - 2026-11-04

### Changed

- Replaced the typed Home-header MBANI label with the approved metallic wordmark.
  Its original SVG paths, silver gradients and proportions are preserved in iOS
  image assets; the frozen master artwork is unchanged.
- Added a required versioned changelog check to the iOS build workflow and a
  changelog file to downloadable build artifacts.
- Added release housekeeping: superseded iOS files move into `outputs/ios/obsolete`
  after the current release is verified. The current folder retains the newest
  IPA, source kit, preview and validation evidence.

### Validation

- Approved source and three exported wordmark asset checksums passed locally.
  Runtime/resource staging passed using the existing checksum-verified cache.
- The archive helper passed a fixture check. Fifteen superseded build 1/2
  artifacts/evidence folders were archived under `obsolete/before-build-3/`,
  retaining validated build 3. Nine completed transfer fragments were removed.
- Native simulator, packaging and visual wordmark checks remain pending. Mac
  run `41886452375` ended before any steps because GitHub could not assign a
  hosted runner after multiple attempts. No build 4 IPA is claimed ready yet.
- The IPA is unsigned; Apple signing/provisioning and physical-device checks
  remain required before claiming a working installation on an iPhone.

## [iOS 2.4.1 build 3] - 2026-11-04

- Restored the Learning Studio charcoal/silver/amber palette and original Home
  composition inside native UIKit views, retaining Liquid Glass navigation.
- Defaulted the first upgraded launch to Dark while retaining subsequent explicit
  appearance choices. Learner progress and protected artwork remained unchanged.
- Four native simulator tests, twenty packaging checks and visual review passed.

## [iOS 2.4.1 build 2] - 2026-11-04

- Added native UIKit Home, course navigation, TextKit lesson reading, Practice,
  Notes, Workspace and Settings with the shared embedded Python/SQLite engine.
- Moved YouTube playback to external links with native manual viewing records.
- Retained protected certificate rendering and advanced document-tool views.
- Native simulator, packaging and PDF-export checks passed; device signing pending.

## [iOS 2.4.1 build 1] - 2026-11-02 to 2026-11-04

- Prepared the embedded iOS learning engine and shared web interface, native file
  sharing, backups and PDF export. Produced the first unsigned iPhone ARM64 IPA.
- Mac/simulator and device packaging checks passed; physical-device signing pending.
