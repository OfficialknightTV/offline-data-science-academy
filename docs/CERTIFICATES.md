# MBANI certificates

The **Certificates** page offers an independent course certificate for Data Science,
Data Analytics and AI Masterclass. Finishing Data Analytics earns a certificate for
Data Analytics alone. A separate whole-Academy award requires the complete Academy.
The existing 19 subject awards remain available.
Certificates describe the currently available curriculum, not the broader planned
curriculum or an accredited qualification.

## Earning a learning certificate

Enter the recipient name as it should appear. The server checks the saved evidence
before issuance; disabled buttons in the interface are only a convenience.

- Subject: all available lessons completed, every required linked practice task
  answered correctly, and the course's mapped checkpoints passed.
- Full course: all mandatory canonical lessons and linked practice; every module checkpoint
  and final at 80% or above; required project/capstone evidence and a recorded rubric
  review matching the current capstone manifest. AI additionally requires all three
  bounded final calculations.
- Academy: all Academy courses plus the retained subject/standalone practice and
  project requirements, with reviewed capstones. The new path level containers do
  not provide smaller shortcut awards.

The explicit checkpoint mapping lives in `content/certificates/policy.json` and is
validated against the seeded curriculum at startup. Optional practice does not
block a certificate. A review may be self-attested; this remains recorded as such
and does not become an independent assessment.

Each issued record freezes the learner name, issue time, curriculum hash and
evidence identifiers, path requirement/module definitions, required exercise IDs and
review metadata. Printed course/Academy records label self-attested reviews and
the limits of a course-completion record. Historical records retain their original
payload and requirements. A SHA-256 digest checks record integrity. Database triggers
prevent updates and deletion; network synchronization rejects a snapshot that
removes or alters an already issued record. Repeating issuance for the same
course, name and curriculum returns the original record. Correct the name before
issuance; issued records deliberately cannot be silently renamed.

Open an earned certificate, then choose **Print / Save as PDF**. The browser
generates an A4 landscape PDF from text and SVG artwork. Download the JSON record
to retain its evidence and integrity digest. These records are included in the
database backup and local/cloud synchronization. Learner record pages remain
behind the Academy's owner access policy; downloaded PDFs can be shared directly.

The course and programme design-preview links are read-only, watermarked and
never create a completion record. No learning certificate was issued to the real
learner during development; the six previously completed lessons were preserved.

## QR verification for course and Academy awards

Every new course, subject and whole-Academy certificate contains a vector QR linked
to its own frozen verification URL. A shared QR exposes only basic award details,
not notes, answers, scores, contact details, submissions or full evidence. Full
record downloads and learner APIs retain owner access. The public page checks the
stored digest and identifies self-attested review where relevant. Preview QRs
explicitly state no award has been issued. Historical records without explicit
public verification remain private; their QR is labelled as a saved-record link
requiring owner sign-in. See [QR update evidence](CERTIFICATE_QR_UPDATE.md).

## Personal creator certificate

The separately authorized creator certificate names **Merveille Okouya Mbani**,
includes `muhammadokouya@gmail.com`, records creating MBANI Data Academy with
assistance from OpenAI Codex, and lists twelve inspected software/research
creations as plain text. Its issuer is **MBANI**. It is an issuer-published creator
record based on the creator declaration and inspected project artifacts; it is
not an OpenAI-issued credential or an independent authorship adjudication.

Record ID: `MBANI-CR-20261030-FD2E0CCFEE56`.

Public verification:
<https://offline-data-science-academy.muhammadokouya.workers.dev/verify/MBANI-CR-20261030-FD2E0CCFEE56>

The certificate's vector QR opens that page. The page exposes only the authorized
creator record and its JSON, verifies its canonical SHA-256 at render time, and
does not query the learner database. A dedicated Cloudflare Access application
permits `/verify/*`; the root Academy and learner APIs retain owner authentication.
Unknown record IDs return 404. The digest detects changed record contents; it is
not a public-key digital signature.

The creator JSON is also attached inside the exported creator PDF. Source
provenance and the exact design references are documented in
`docs/CREATOR_RECORD_EVIDENCE.md`.

## Print masters and image exports

Final artifacts are in `output/pdf/`. The PDFs are single-page A4 documents with
embedded fonts and original vector artwork. Each has a separate 600 DPI PNG:

- Creator: 4,958 by 7,016 pixels, portrait.
- Course and programme previews: 7,016 by 4,958 pixels, landscape.

The vector PDFs remain sharp when enlarged. File sizes are determined by the
content and lossless compression rather than padded to a target number of MB.
`certificate-export-manifest.json` records dimensions, embedded font checks,
sizes and SHA-256 file hashes. Original locked MBANI artwork remains byte-for-byte
unchanged. The black page is intentional; use a print service that supports the
desired dark background, paper and trim.

The new path and three-path programme previews have separate 600 DPI exports.
`path-certificate-export-manifest.json` records their one-page/font checks and hashes.
Large exports stay outside the app bundle. See `AI_MASTERCLASS_RELEASE.md` for the
release verification and validation limits.
