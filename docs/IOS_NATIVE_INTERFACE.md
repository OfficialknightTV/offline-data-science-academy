# Native iPhone interface

The iOS target is a compiled ARM64 iPhone application with a bundled CPython
runtime and a private SQLite learner database. It does not need a hosted website
or local HTTP server to use its bundled lessons and practice.

The previous build (2.4.1, build 1) used `AcademyViewController` and `WKWebView`
for the main interface. Swift handled file sharing and PDF export; the embedded
web interface reused the existing lesson rendering, assessment forms and grading
flows. This preserved the Academy's established content and learner records, but
also brought its web page layouts into the iPhone app. The five supplied images
document cropping, oversized workspace navigation, narrow content and a failed
YouTube embed. They do not independently identify which binary was installed on
the phone.

Build 2 replaces the main interface with UIKit. The application starts through
`UIWindowSceneDelegate` into a native tab controller. Home, Courses, module
roadmaps, lesson sections, Practice and its answer editor, Workspace, Notes,
search, progress, Settings and catalogue lists use native controls. Lesson text
uses TextKit rather than loading an HTML page. Navigation bars, tab bars, sheets,
scrolling, keyboard avoidance and Dynamic Type use the system's iOS behaviour.

Build 3 restores the existing MBANI Learning Studio visual identity inside those
native views. It uses the same charcoal, card, silver-text, border and amber
colours from `frontend/studio.css`. Home again has the original large greeting,
Explore courses link, bordered Continue learning card and progress strip rather
than a generic settings-style list. The approved silver mark is unchanged.
Native navigation and toolbars retain their iOS Liquid Glass materials.

Build 4 source replaces the typed Home-header MBANI label with the original
metallic wordmark. Transparent 1x/2x/3x images preserve the approved SVG paths,
silver gradients and 784:132 viewBox proportions. UIKit displays the artwork in
its original rendering mode. `mobile/ios/wordmark-manifest.json` records source
and exported-image checksums. Its simulator build is still pending validation.

## Design and platform boundaries

Apple's current [iOS 27 page](https://www.apple.com/os/ios/) describes Liquid
Glass refinements and improved contrast/readability. The build uses Xcode 27.1
and the iOS 27.1 SDK on the official `xcode-27` hosted runner. Standard UIKit
navigation is used without painting opaque custom bar backgrounds. Appearance
defaults to the branded Dark appearance on the first build 3 launch. Subsequent
explicit System/Light/Dark choices are retained. This is an implementation using
Apple's controls, not a claim of Apple certification or a complete manual
accessibility review. The minimum deployment target remains iOS 16; older
versions use their own system appearance.

The platform UI changes are limited to `mobile/ios` and its manual build workflow.
The website, PC app and other platform themes retain their existing source.
The native app copies the approved MBANI icon bytes into its iOS image asset;
the original artwork and certificate templates are unchanged.

## Remaining web components

Protected certificate HTML is still rendered by WebKit so the exact MBANI
document templates and PDF pagination remain intact. Project submission,
assessment detail forms, the prompt workshop and AI library retain explicit
document/tool views. Their catalogue/navigation screens are native; the complex
editors have not all been rewritten as native forms. They share the same local
learning engine. A full native rewrite of every advanced tool remains additional
work; it is not blocked by a need to host the Academy online.

The iOS-only compatibility script `App/native-tools.js` applies phone layout and
copy fixes within those retained tool views. It is not served by the website and
is not injected into the protected certificate viewer.

## YouTube and offline copy

Native lesson video support opens the validated video ID in the official
YouTube HTTPS watch URL, using the YouTube app or browser. It does not create an
iframe or leave a button in an indefinite loading state. This avoids the
embedded player failure shown in the report. YouTube
[documents error 153](https://developers.google.com/youtube/iframe_api_reference#onError)
as missing HTTP Referer or equivalent client identification; the screenshot
alone does not prove the exact request headers that caused it.

Playback needs internet and is outside the Academy. The app explains that
bookmarks and watched markers must be saved manually, retains those records
through the existing video-progress API and reloads them when reopening the
sheet. The copy says the lesson stays available offline on this iPhone/iPad.

## Learner records and delivery

The bundle identifier remains `com.mbani.academy`. Native screens and retained
document views share one interpreter/serial queue and the same
`Application Support/MBANIAcademy` data directory as build 1. Lesson/exercise IDs,
grading gates, reading positions, Notes, backups and certificate eligibility use
the existing routes. Saved appearance/course settings are adopted when native
preferences do not yet exist. No reset, regrading or automatic cloud merge is
introduced. Deleting the app still removes its private data; export an Academy
backup before changing installation/signing arrangements.

The deliverable is explicitly an unsigned device IPA. Apple signing and an
appropriate provisioning profile are still required for physical installation.
Simulator checks and package validation do not establish a physical iPhone
installation, VoiceOver review, external YouTube playback or App Store approval.
See the latest iOS validation record for the actual tested source and artifact.
