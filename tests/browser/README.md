# Connected Studio browser checks

Start `python scripts/studio_preview.py` from the repository. Port 8001 must be free. It copies the current content/frontend into a temporary workspace, creates a fresh synthetic learner and adds the `X-MBANI-Preview: synthetic` marker. The checks refuse any server without that marker. Stopping the server removes its temporary learner records; the real database, sync credentials and workspace are not used.

With the existing Playwright CLI available:

```powershell
npx --offline --package @playwright/cli playwright-cli -s=studio-test open http://127.0.0.1:8001/#dashboard
npx --offline --package @playwright/cli playwright-cli -s=studio-test run-code --filename tests/browser/studio_workflow.js
npx --offline --package @playwright/cli playwright-cli -s=studio-test run-code --filename tests/browser/studio_layout.js
npx --offline --package @playwright/cli playwright-cli -s=studio-test run-code --filename tests/browser/studio_edges.js
npx --offline --package @playwright/cli playwright-cli -s=studio-test run-code --filename tests/browser/studio_navigation.js
npx --offline --package @playwright/cli playwright-cli -s=studio-test run-code --filename tests/browser/studio_content_layout.js
npx --offline --package @playwright/cli playwright-cli -s=studio-test close
```

Run in this order on the same fresh fixture. The workflow checks failed-save recovery without completing lessons or starting assessments. Edge cases add synthetic project submissions and self-attested review records, recover Notes drafts, stub cloud evidence upload, and delay cursor/Notes responses. No real certificate is issued and no evidence file is uploaded to Cloudflare. YouTube playback is not started.

The layout checks cover six connected Analytics screens at 1440, 1024, 390 and 320 CSS pixels in both themes, plus the large-text preference and a 720px reflow layout equivalent to a 1440px window at 200% zoom. This automated layout simulation is not a manual browser-zoom or screen-reader audit.

Screenshots are written to ignored `output/playwright/`. The Python section/cursor regression tests remain part of `python scripts/final_validation.py`.

For the original applied cases, start `python scripts/studio_preview.py --case-review`, then run `tests/browser/shop_pilot.js` and `tests/browser/sql_case.js` with the same CLI. Only synthetic prerequisite completions/evidence files are seeded; no real learner data is read. The case checks verify explicit answer access, Notes recovery, bounded feedback, submission/review separation, responsive layouts and absence of implicit completion/external calls.
