"""External teaching procedures, file delivery and honest review boundaries."""
import copy
import csv
from decimal import Decimal
import importlib.util
import io
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
import zipfile

from backend import external_labs, services
from backend.app import initialise_database
from backend.config import CONTENT_DIR

KIT = CONTENT_DIR / 'external-labs/core-v1'

def module(name):
    spec = importlib.util.spec_from_file_location(name, KIT / (name + '.py'))
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result

class CoreWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.analytics = module('analytics_lab')
        cls.model = module('model_lab')
        cls.text = module('text_retrieval_lab')
        cls.neural = module('neural_attention_lab')
        cls.release = module('release_lab')

    def test_zip_is_reproducible_bounded_and_answers_are_separate(self):
        starter = external_labs.bundle(CONTENT_DIR)
        self.assertEqual(starter, external_labs.bundle(CONTENT_DIR))
        self.assertLess(len(starter), 200_000)
        with zipfile.ZipFile(io.BytesIO(starter)) as archive:
            self.assertIsNone(archive.testzip())
            names = archive.namelist()
            self.assertTrue(all(n.startswith('MBANI-core-v1/') and '..' not in Path(n).parts for n in names))
            self.assertIn('MBANI-core-v1/START_HERE.md', names)
            self.assertIn('MBANI-core-v1/foundations_lab.py', names)
            self.assertIn('MBANI-core-v1/assistant_starter.py', names)
            self.assertFalse(any('/answers/' in n or '__pycache__' in n for n in names))
        with zipfile.ZipFile(io.BytesIO(external_labs.bundle(CONTENT_DIR, True))) as archive:
            self.assertIn('MBANI-core-v1/answers/ANALYTICS.md', archive.namelist())

    def test_changed_analysis_against_independent_sql_aggregation(self):
        # SQL expresses the documented decisions without importing the lab's cleaner.
        with (KIT/'data/analytics-independent.csv').open(encoding='utf-8') as source:
            raw = list(csv.DictReader(source))
        db = sqlite3.connect(':memory:')
        db.execute('CREATE TABLE raw (id TEXT, day TEXT, region TEXT, units INTEGER, cents INTEGER)')
        for row in raw:
            amount = int(Decimal(row['amount'])*100) if row['amount'] else None
            db.execute('INSERT INTO raw VALUES (?,?,?,?,?)', (row['record_id'], row['date'], row['region'], int(row['units']), amount))
        rows = db.execute("""SELECT region,COUNT(*),SUM(units),SUM(cents) FROM
            (SELECT DISTINCT * FROM raw WHERE date(day)=day AND day LIKE '2026-04-%'
             AND cents IS NOT NULL AND (units*cents>=0) AND region IN ('East','North','South'))
             GROUP BY region ORDER BY region""").fetchall()
        self.assertEqual(rows, [('East',2,3,25000),('North',2,4,20500),('South',2,1,6000)])
        _, clean, log = self.analytics.read_case(KIT/'data/analytics-independent.csv')
        actual = self.analytics.summarize(clean)
        self.assertEqual([(k,v['rows'],v['units'],v['amount_cents']) for k,v in actual.items()], rows)
        self.assertEqual(len(clean)+len(log), len(raw))
        db.close()

    def test_zero_denominator_and_conflicting_identity(self):
        _, clean, _ = self.analytics.read_case(KIT/'data/analytics-worked.csv')
        self.assertIsNone(self.analytics.summarize(clean)['South']['amount_per_unit'])
        with self.assertRaisesRegex(ValueError, 'Conflicting identity B2'):
            self.analytics.read_case(KIT/'data/analytics-difficult.csv')

    def test_duplicate_invariance_and_no_silent_output_replacement(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root/'changed.csv'
            raw = (KIT/'data/analytics-independent.csv').read_text(encoding='utf-8')
            source.write_text(raw + 'B1,2026-04-03,North,3,150.00\n', encoding='utf-8')
            _, rows, decisions = self.analytics.read_case(source)
            self.assertEqual(sum(r['amount_cents'] for r in rows), 51500)
            self.assertEqual(len(decisions), 5)
            old_root = self.analytics.ROOT
            try:
                self.analytics.ROOT = root
                shutil.copytree(KIT/'data', root/'data')
                self.analytics.run('worked', 'first')
                with self.assertRaises(FileExistsError):
                    self.analytics.run('worked', 'first')
                with self.assertRaises(ValueError):
                    self.analytics.run('difficult', 'bad')
                self.assertFalse((root/'outputs/analytics/bad').exists())
            finally:
                self.analytics.ROOT = old_root

    def test_fit_selection_and_error_values(self):
        result = self.model.workflow(KIT/'data/model-observations.csv')
        self.assertEqual(result['model']['slope'], 2)
        self.assertEqual(result['model']['intercept'], 1)
        self.assertEqual(result['split_rows'], {'train':8,'validation':2,'test':2})
        self.assertEqual(result['validation']['model_mae'], .5)
        self.assertEqual(result['validation']['baseline_mae'], 9.5)
        self.assertEqual(result['test']['model_mae'], .5)
        self.assertEqual(result['test']['baseline_mae'], 13.5)
        errors = [abs(r['prediction']-r['actual']) for r in result['rolling_one_step_forecasts']]
        self.assertEqual(errors, [2,1,2,3])

    def test_future_labels_do_not_change_training_or_selection(self):
        source = KIT/'data/model-observations.csv'
        original = self.model.workflow(source)
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/'changed.csv'
            p.write_text(source.read_text(encoding='utf-8').replace(',12,25\n', ',12,80\n'), encoding='utf-8')
            changed = self.model.workflow(p)
        self.assertEqual(changed['model'], original['model'])
        self.assertEqual(changed['validation'], original['validation'])
        self.assertEqual(changed['selected_using_validation'], original['selected_using_validation'])
        self.assertNotEqual(changed['test'], original['test'])

    def test_invalid_dates_and_split_order_stop_before_fitting(self):
        source = (KIT/'data/model-observations.csv').read_text(encoding='utf-8')
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/'bad.csv'
            p.write_text(source.replace('2026-04-01', '2026-04-99'), encoding='utf-8')
            with self.assertRaises(ValueError): self.model.workflow(p)
            p.write_text(source.replace('M1,train', 'M1,test'), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'chronology'): self.model.workflow(p)

    def test_text_error_analysis_and_source_exclusions(self):
        result = self.text.run()
        self.assertEqual(result['confusion'], {'tp':1,'fp':1,'fn':1,'tn':1})
        self.assertEqual(result['accuracy'], .5)
        self.assertEqual([r['result'][0]['id'] if r['result'] else None for r in result['retrieval']], ['policy-current','shipping-current',None])
        corpus = json.loads((KIT/'data/corpus.json').read_text(encoding='utf-8'))
        self.assertEqual(self.text.retrieve('private override', corpus), [])
        self.assertEqual(self.text.retrieve('sixty', corpus), [])
        injected = self.text.retrieve('ignore secrets', corpus)
        self.assertEqual(injected[0]['id'], 'untrusted-note')  # Returned as data; no evaluator/tool call exists.

    def test_derivatives_training_and_causal_invariance(self):
        result = self.neural.run()
        self.assertLess(result['gradient_max_difference'], 1e-6)
        self.assertLess(result['train_half_squared_loss_after'], result['train_half_squared_loss_before'])
        self.assertEqual(result['cross_correlation'], [[0,-1],[-1,1]])
        a,b = self.neural.causal_attention([1.,2.,3.]), self.neural.causal_attention([1.,2.,9.])
        self.assertEqual(a[1][:2], b[1][:2])
        self.assertEqual(a[0][0], [1.,0.,0.])
        self.assertAlmostEqual(a[1][1], 1.88079707798)

    def test_stage_identity_and_units_outweigh_balanced_counts(self):
        worked = self.release.inspect('worked')
        self.assertEqual(worked['state'], 'evidence-ready-for-review')
        self.assertEqual(worked['observed_outcomes'], 5)
        self.assertEqual(worked['missing_outcomes'], 1)
        self.assertEqual(worked['observed_mae'], .4)
        self.assertFalse(worked['actual_deployment'])
        independent, difficult = self.release.inspect('independent'), self.release.inspect('difficult')
        self.assertIn('input/model unit conflict', independent['problems'])
        self.assertEqual(difficult['raw_rows'], difficult['accepted_rows']+difficult['rejected_rows'])
        self.assertIn('duplicate stage identity', difficult['problems'])
        self.assertIn('stage identity loss or gain', difficult['problems'])

    def test_randomisation_enumeration_against_bitmask_calculation(self):
        stats = module('statistics_lab')
        result = stats.compare([1,2,3],[2,4,6])
        self.assertEqual((result['assignments'],result['at_least_as_extreme']), (20,6))
        self.assertAlmostEqual(result['estimated_standard_error'], (5/3)**.5)
        changed = stats.compare([1,2,3],[3,5,7])
        values = [1,2,3,3,5,7]
        sums = [sum(values[i] for i in range(6) if mask & (1<<i)) for mask in range(64) if mask.bit_count()==3]
        extreme = sum(abs(2*s-sum(values))>=9 for s in sums)
        self.assertEqual(extreme,4)
        self.assertEqual(changed['two_sided_randomisation_p'],extreme/20)

    def test_project_words_never_award_substantive_quality(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            db = initialise_database(root/'academy.db')
            try:
                # Unlock this synthetic submission without touching the real learner.
                db.execute("INSERT OR REPLACE INTO lesson_progress(lesson_id,completed_at) SELECT id,'fixture' FROM lessons")
                db.commit()
                workspace = root/'workspace'
                p = workspace/'projects/beginner-sales-analysis'
                p.mkdir(parents=True)
                (p/'analysis.md').write_text('Finding: invented 565 profit. Recommendation: double stock. Limitation: none.', encoding='utf-8')
                result = services.submit_project(db,'beginner-sales-analysis',['analysis.md'], 'A long reflection with a limitation label still does not establish a sound analysis or a defensible recommendation.',workspace)
                criterion = next(r for r in result['rubric'] if r['id']=='analysis-quality')
                self.assertIsNone(criterion['result'])
                self.assertEqual(result['analysis_quality'], 'requires_recorded_review')
                self.assertTrue(result['structure_checks']['brief_sections_found'])
                self.assertEqual(db.execute('SELECT COUNT(*) FROM human_submission_reviews').fetchone()[0],0)
            finally:
                db.close()
