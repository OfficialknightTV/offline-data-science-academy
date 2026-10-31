# Course certificates and QR verification - 31 October 2026

Each completed Academy course earns its own certificate: Data Science, Data Analytics or AI Masterclass. Data Analytics completion does not require completing the other courses. The whole-Academy certificate is a separate award requiring all Academy evidence. Certificate titles and print headers no longer describe a "Three-Path Programme"; internal learning-path IDs remain stable for existing links and progress.

## Verification

Every newly issued certificate freezes its HTTPS verification URL alongside its immutable record. The printed QR is vector SVG, generated locally with a vendored MIT-licensed pure Python encoder. It makes no external QR-service request and adds no pip dependency to the app.

The QR opens `/verify/certificate/MBANI-<opaque random ID>`. Only the explicitly published summary is returned: recipient, award title/type, issuer, issue date, certificate ID, integrity digest, verification URL and review basis. Notes, contact details, answers, assessment scores, artifact paths and full completion evidence remain private. There is no public directory or search endpoint. Verification URLs are capability links: share a certificate or its QR only when its basic details should be visible to the recipient.

The server checks the saved record digest before reporting it as verified. This is the issuer's completion record, not a public-key signature or independent professional certification. Self-attested reviews remain labelled. Unknown IDs return 404. Preview QR codes open a page explicitly saying no certificate has been issued.

Historical issued payloads are not modified or automatically published. If an older record has no explicit verification URL, its current printed QR opens its private saved record and is labelled as requiring owner sign-in. The existing public creator record, its QR, PDF and artwork are unchanged.

## Checks

- Full offline gate: 135 tests passed; educational/content/accessibility checks, startup, syntax and lesson renderer passed.
- Fifteen focused browser checks passed on an isolated Analytics-only learner: Analytics award enabled, other course and Academy awards locked, scoped title/evidence, QR destination, private-field exclusion, preview labels, mobile layout and no external QR requests.
- An independent ZXing decoder read all five exported preview QR codes and both synthetic issued PDFs, including a 100-character recipient name. Every PDF remained one page.
- Separate 600 DPI exports measure 7016 x 4958 pixels, with embedded fonts and vector QR artwork. Updated manifests include hashes and successful decode checks.
- Synthetic course certificates exist only in isolated QA databases. No course award was issued to the real learner during testing.

Runtime/deployment readback is recorded after publishing below.
