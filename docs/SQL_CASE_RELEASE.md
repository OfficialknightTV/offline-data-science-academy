# Original historical-price SQL investigation

Status: built and validated; live status is recorded in DEPLOYMENT_STATUS.md.

The unit extends three existing SQL lessons with original worked, guided, changed independent and difficult investigations. Four input variants contain 249 order lines and 130 raw history records. Guided data reproduces 100 lines becoming 600 joined combinations. The complete repair distinguishes exact copies, gaps, conflicting/overlapping intervals, missing/zero prices, invalid calendar periods, unsupported orders, reporting boundaries and currency. It conserves every source line and labels the result catalogue value at ordering, not revenue or profit.

The 27KB starter includes frozen CSVs, dictionary, explicit policy, provenance/data licence, hashes, three original teaching walkthroughs, staged hints, templates, a deliberately partial run and a free Python/SQLite workspace. Answers are separate, with full row logs, checked metrics, a currency running view and portable reproduction. Eight additional bounded checks provide targeted feedback. An optional evidence project requires the saved analysis, log and brief; file checks and recorded self-attested judgement remain separate.

Executed verification: Python 3.14.5 / SQLite 3.50.4; four-row values 2000,1200,2100,700 cents and running values 2000,3200,5300,6000; all changed variants; separate raw-only Python derivation with zero line/metric differences; 27 focused tests including invalid intervals, missing candidates, false DISTINCT repairs, tie/currency windows and cache-version stability. Extracted answer reproduction succeeded outside the repository. The complete release gate passed 222 tests.

A fresh disposable learner passed 40 SQL browser checks at 1440/1024/390/320px in both themes; the shop's 37 browser checks also passed. Starter browser downloads for both cases saved with correct filenames and bytes matching HTTP/ZIP CRC and raw-source verification. This resolves the previous controlled-browser disk-save limitation for the retested browser; the earlier pilot record remains historical evidence. No external calls, video playback, implicit completion or assessment start occurred.

Interpreter cache files are excluded from curriculum hashing and deployment resources, so executing a local helper cannot change a version through machine-specific .pyc bytes. No runtime dependency/table, AI API, paid subscription, model or automatic installation is added. The installed standard-library workflow is tested; a third-party database GUI, real learner usability and independent human pedagogy review are not claimed. Preserved requirement fixtures cover all original courses, 13 mandatory Academy projects, learner rows/workspace and immutable synthetic issued records.

See SQL_CASE_COVERAGE.md and SQL_CASE_VALIDATION.json. This is a complete release unit within the approved broader quality work, which is still in progress.
