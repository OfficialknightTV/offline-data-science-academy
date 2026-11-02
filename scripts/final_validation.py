"""Run the Academy's offline release gates in one repeatable command."""
from __future__ import annotations

import subprocess
import sys
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(label: str, command: list[str]) -> bool:
    print(f"\n== {label} ==")
    result = subprocess.run(command, cwd=ROOT)
    return result.returncode == 0


def documentation_gate() -> bool:
    required = {
        "docs/LEARNER_ACCESS.md": (
            "First-time installation", "Backup", "Restore", "Ollama", "Jupyter",
            "workspace\\capstones", "py -3", "separate Jupyter command window",
        ),
        "docs/RELEASE_VALIDATION.md": ("What the automated gate proves", "Review still required"),
        "docs/REVIEW_RECORD_TEMPLATE.md": ("Learner lifecycle walkthrough", "Desktop browser and accessibility walkthrough", "Release decision"),
    }
    problems = []
    for relative, phrases in required.items():
        path = ROOT / relative
        if not path.is_file():
            problems.append(f"missing {relative}")
            continue
        body = path.read_text(encoding="utf-8").casefold()
        problems.extend(f"{relative} missing '{phrase}'" for phrase in phrases if phrase.casefold() not in body)
    if not (ROOT / "scripts" / "verify_install.ps1").is_file():
        problems.append("missing scripts/verify_install.ps1")
    launcher = ROOT / "START_ACADEMY.cmd"
    if not launcher.is_file():
        problems.append("missing START_ACADEMY.cmd")
    else:
        launcher_body = launcher.read_text(encoding="utf-8").casefold()
        if "py -3" not in launcher_body:
            problems.append("START_ACADEMY.cmd lacks the documented py -3 fallback")
    jupyter_module = ROOT / "backend" / "jupyter.py"
    if not jupyter_module.is_file() or "CREATE_NEW_CONSOLE" not in jupyter_module.read_text(encoding="utf-8"):
        problems.append("Jupyter launch does not provide the documented separate command window")
    if problems:
        print("Documentation gate failed: " + "; ".join(problems))
        return False
    print("Documentation gate passed: learner lifecycle and release review guides are present.")
    return True


def main() -> int:
    python = sys.executable
    checks = [
        ("Documentation", None),
        ("Content QA", [python, "scripts/content_qa.py"]),
        ("Educational content screen", [python, "scripts/educational_content_check.py"]),
        ("Accessibility QA", [python, "scripts/accessibility_check.py"]),
        ("Academy health", [python, "scripts/academy_health.py"]),
        ("Frontend syntax", ["node", "--check", "frontend/app.js"]),
        ("Learning views syntax", ["node", "--check", "frontend/experience.js"]),
        ("Account UI syntax", ["node", "--check", "frontend/account.js"]),
        ("Appearance syntax", ["node", "--check", "frontend/theme.js"]),
        ("Cloud UI syntax", ["node", "--check", "frontend/cloud.js"]),
        ("Certificate UI syntax", ["node", "--check", "frontend/certificates.js"]),
        ("AI UI syntax", ["node", "--check", "frontend/ai.js"]),
        ("Path UI syntax", ["node", "--check", "frontend/paths.js"]),
        ("Video UI syntax", ["node", "--check", "frontend/videos.js"]),
        ("Studio shell syntax", ["node", "--check", "frontend/studio.js"]),
        ("Guided lesson syntax", ["node", "--check", "frontend/guided.js"]),
        ("Case workspace syntax", ["node", "--check", "frontend/cases.js"]),
        ("Shop case independent reconciliation", [python, "scripts/check_shop_case.py"]),
        ("SQL case independent reconciliation", [python, "scripts/check_sql_case.py"]),
        ("SQL case portable reproduction", [python, "content/case-packs/sql-join-v1/solutions/reproduce.py", "--compare"]),
        ("AI case independent field and arithmetic derivation", [python, "scripts/check_ai_case.py"]),
        ("AI case portable reproduction", [python, "content/case-packs/ai-evidence-v1/solutions/reproduce.py", "--compare"]),
        ("Lesson rendering", ["node", "tests/test_lesson_renderer.cjs"]),
        ("Regression suite", [python, "-m", "unittest", "discover", "-s", "tests", "-q"]),
    ]
    if shutil.which("powershell"):
        checks.insert(1, ("Windows installation verifier", ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "scripts/verify_install.ps1"]))
    results = [(label, documentation_gate() if command is None else run(label, command)) for label, command in checks]
    failed = [label for label, passed in results if not passed]
    if failed:
        print(f"\nACADEMY FINAL VALIDATION: FAILED ({', '.join(failed)})")
        return 1
    print("\nACADEMY FINAL VALIDATION: ALL OFFLINE GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
