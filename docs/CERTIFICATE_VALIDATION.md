# Certificate validation — 2026-10-30

## Automated and interactive checks

- Complete offline release gate passed: **104 regression tests**, Windows install
  verification, documentation, content, educational-content screen, accessibility
  shell, startup, JavaScript syntax including certificates, and lesson rendering.
- Eleven certificate-specific tests cover incomplete-work rejection, required
  practice/checkpoints, whole-programme projects and capstone review, immutable
  and idempotent issuance, snapshot retention, escaped print output, downloads,
  creator-record integrity/tampering, and the public registry's restricted scope.
- Thirteen browser assertions passed against the separate
  `.academy-sync/certificate-preview.db`: course/Academy issuance, recipient and
  frozen evidence, record download, removal of preview watermark only for issued
  records, capstone evidence, mobile layout and exclusion of learner IDs from the
  public registry. Synthetic records were never copied into the real database.
- Creator, course-preview and programme-preview PDFs render as exactly one A4
  page each. All referenced font subsets are embedded. Final 600 DPI images were
  inspected; text, rules, original SVG artwork and QR are legible without overlap.
  A separate jsQR decoder recovered the exact live verification URL from the
  exported creator PNG.

## Live readback

Worker deployment: `b96aeaa2a29b4ca6b25a91335db528ab`.

`python cloudflare/verify.py` passed after deployment: cloud Python returned 22,
SQL passed, curriculum hashes matched, recovered snapshot integrity passed, local
and cloud learner digests matched, stale upload returned 409, and unauthenticated
sync returned 401. Cloud revision was 4; six real lessons remained completed.
Both pre-upgrade snapshots were saved under the ignored `.academy-sync/` folder.

Unauthenticated HTTPS checks:

| Route | Result |
| --- | --- |
| Published creator verification page | 200; exact name and complete document |
| Published creator JSON | 200; identical payload and canonical SHA-256 |
| Creator page HEAD | 200; empty response body |
| Creator page POST | 405 |
| Unknown or private learner ID under `/verify/` | 404 |
| `/api/certificates` | 302 to Cloudflare Access |
| Academy `/` | 302 to Cloudflare Access |

The public page was also opened and visually inspected in Chromium. Cloudflare
Access readback confirmed an Everyone/Bypass policy scoped only to `/verify/*`,
the existing separately authenticated device-sync route, and the unchanged
owner-email Allow policy for the Academy root.

## Limits

These are MBANI completion/creator records. They do not establish external
accreditation, independent identity verification or exclusive authorship. The
creator record's published basis is explicit. Capstone reviews preserve the
existing distinction between self-attestation and an independent review. Some
available course paths have initial coverage; certificates refer to that
available curriculum edition rather than every planned topic.

Physical paper/printer output and a scan by a separate phone camera were not
tested. PDF font embedding, dimensions and a software decode of the final QR
were tested. Intermittent network TLS timeouts required retrying live checks;
the final readback passed.
