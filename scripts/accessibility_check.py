"""Small offline accessibility gate for the Academy shell."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check() -> list[str]:
    html = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    js = (ROOT / "frontend" / "app.js").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "styles.css").read_text(encoding="utf-8")
    issues: list[str] = []
    if '<html lang="en">' not in html:
        issues.append("Document language is missing.")
    if 'name="viewport"' not in html:
        issues.append("Responsive viewport metadata is missing.")
    if 'nav aria-label=' not in html:
        issues.append("Primary navigation has no accessible label.")
    if 'route-announcement' not in html or 'aria-live="polite"' not in html:
        issues.append("Route changes are missing a polite status announcement.")
    if 'async function route()' not in js or 'announceRoute()' not in js or 'heading.focus()' not in js:
        issues.append("Route changes do not announce and focus the current page heading.")
    if 'wrapResponsiveTables' not in js or '.table-scroll' not in css:
        issues.append("Responsive data tables are not wrapped for narrow screens.")
    if 'nav a:focus-visible' not in css:
        issues.append("Keyboard focus styling is missing for navigation.")
    for href, label in re.findall(r'<a href="([^"]+)"[^>]*aria-label="([^"]+)"', html):
        if not label.strip():
            issues.append(f"Navigation link {href} has an empty accessible name.")
    return issues


if __name__ == "__main__":
    problems = check()
    if problems:
        print("ACADEMY ACCESSIBILITY QA: FAILED")
        print("\n".join(f"- {problem}" for problem in problems))
        raise SystemExit(1)
    print("ACADEMY ACCESSIBILITY QA: OK - shell accessibility checks passed.")
