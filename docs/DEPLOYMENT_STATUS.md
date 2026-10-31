# Academy deployment status

31 October 2026: Studio source is validated and staged for deployment.

- Canonical website: https://offline-data-science-academy.muhammadokouya.workers.dev/#dashboard
- Current live version before Studio: `cbf1562e-5991-46e8-a1c1-74880e97406a`.
- Staged UI version: `mbani-studio-amber-v1`.
- Local installation: `START_ACADEMY.cmd` / http://127.0.0.1:8000/#dashboard
- Isolated synthetic preview: `python scripts/studio_preview.py` / http://127.0.0.1:8001/#dashboard

The stable cloud site stays available during the upgrade. Both learner copies are backed up; sync stays paused until matching versions and preserved records are verified. See `STUDIO_VALIDATION.md` for the release checks. This file is updated with the exact live version after deployment.
