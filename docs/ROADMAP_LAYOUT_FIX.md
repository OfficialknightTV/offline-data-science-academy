# Course roadmap header repair

The module header previously placed the title and progress inline in an unlabelled span. A space-between flex row pushed that text toward the middle, and the explicit chevron appeared alongside a second plus/minus pseudo-element. This reproduced the supplied Analytics and Data Science screenshots.

The header now has fixed number/indicator columns and a flexible text column. The title and progress occupy separate left-aligned lines with an explicit gap; long text wraps inside that column. One amber chevron changes direction with the native open state. Cache-versioned CSS/paths assets load the repair after a refresh. Native details/summary, keyboard focus, prerequisites, progress and certificate eligibility are preserved.

The synthetic preview passed 65 focused browser assertions across all three courses, light/dark themes and 1920/1440/1024/390/320px. Checks inspect geometric separation, a single indicator, no overflow, keyboard operation, unchanged completion/eligibility and no implicit assessment/external call. Desktop and mobile screenshots were visually inspected. The full gate passed 222 tests. No independent screen-reader or owner-login Cloudflare UI audit is claimed. Live/source/preservation evidence is in ROADMAP_LAYOUT_FIX.json and DEPLOYMENT_STATUS.md.
