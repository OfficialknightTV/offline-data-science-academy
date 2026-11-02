"""Serve an isolated, disposable Studio learner for the connected browser checks."""
from pathlib import Path
import os
import json
import shutil
import sys
import tempfile

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))


def main():
    with tempfile.TemporaryDirectory(prefix='mbani-studio-preview-') as folder:
        root = Path(folder)
        for name in ('content', 'frontend'):
            shutil.copytree(REPO / name, root / name)
        os.environ['ACADEMY_PROJECT_ROOT'] = str(root)
        from backend.app import create_server, initialise_database
        connection = initialise_database()
        connection.executemany('INSERT OR REPLACE INTO settings(key,value) VALUES (?,?)',
                               [('learning_path', 'data-analytics'), ('appearance', 'light')])
        if '--case-review' in sys.argv:
            document = json.loads((root/'content/curriculum/curriculum.json').read_text(encoding='utf-8'))
            graph = {lesson['id']:lesson['prerequisites'] for lesson in document['lessons']}
            pending = ['analytics-decision-contract','analytics-spreadsheet-cleaning','analytics-spreadsheet-formulas','analytics-decision-brief','sql-join-relational-tables','sql-ctes-and-query-stages','sql-window-functions','ai-research-verification','ai-business-reasoning','ai-master-prompts','ai-services','ai-client-delivery','ai-product-validation','ai-product-distribution']
            prepared = set()
            while pending:
                lesson = pending.pop()
                for prerequisite in graph[lesson]:
                    if prerequisite not in prepared:
                        prepared.add(prerequisite)
                        pending.append(prerequisite)
            connection.executemany('INSERT OR REPLACE INTO lesson_progress(lesson_id,completed_at) VALUES (?,?)',
                                  [(lesson,'2026-10-31T12:00:00+00:00') for lesson in prepared])
        connection.commit()
        connection.close()
        case_source = root/'content/case-packs/shop-revenue-v1/solutions/independent'
        if case_source.is_dir():
            target = root/'workspace/projects/analytics-shop-investigation-v1'
            target.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(case_source/'cleaned_sales.csv',target/'analysis.csv')
            shutil.copyfile(case_source/'decision_log.csv',target/'decision-log.csv')
            (target/'brief.md').write_text('Synthetic interface fixture only. Finding: review the supplied independent data. Recommendation: inspect the exact source and calculations. Limitation: this fixture is not a learner or substantive human review. '*2,encoding='utf-8')

        sql_source = root/'content/case-packs/sql-join-v1'
        if sql_source.is_dir():
            target = root/'workspace/projects/analytics-sql-cardinality-v1'
            target.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(sql_source/'solutions/reconcile.sql',target/'analysis.sql')
            shutil.copyfile(sql_source/'solutions/independent/decision_log.csv',target/'decision-log.csv')
            (target/'brief.md').write_text('Synthetic UI fixture. Finding: inspect source lines, periods and currency. Recommendation: use the complete query and exception reconciliation. Limitation: this is not a learner or substantive human review. '*2,encoding='utf-8')

        ai_source = root/'content/case-packs/ai-evidence-v1'
        if ai_source.is_dir():
            target = root/'workspace/projects/ai-evidence-offers-v1'
            target.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ai_source/'solutions/independent/grounded_catalogue.csv',target/'analysis.csv')
            shutil.copyfile(ai_source/'solutions/worked/claim-ledger.csv',target/'claim-ledger.csv')
            for name in ['service-proposal.md','service-handoff.md','product-template.csv','product-example.csv','product-readme.md','product-listing.md','decision-brief.md']:
                shutil.copyfile(ai_source/'solutions/worked'/name,target/name)
            # Deliberately labelled file-structure fixture, never a learner result or human review.
            (target/'decision-brief.md').write_text('Synthetic UI fixture only. Finding: source authority and modeled money need review. Recommendation: inspect both service and product artifacts. Limitation: these fixture files are not a learner submission, commercial readiness or substantive human judgement. '*2,encoding='utf-8')

        evidence = root / 'workspace/projects/analytics-guided-sales'
        evidence.mkdir(parents=True, exist_ok=True)
        (evidence / 'studio-calculations.sql').write_text(
            '-- Synthetic Studio UI fixture. Not a learner award.\n'
            'SELECT region, SUM(revenue) AS revenue FROM sales GROUP BY region;\n', encoding='utf-8')
        (evidence / 'studio-brief.md').write_text(
            '# Synthetic Studio UI evidence\nFinding: the supplied six-row example is small.\n'
            'Recommendation: validate totals before extending analysis.\n'
            'Limitation: synthetic data cannot establish real customer demand.\n'
            'Dashboard specification: totals, regional comparisons and explicit filters.\n', encoding='utf-8')
        server = create_server(8001)
        original = server.RequestHandlerClass.end_headers
        def preview_headers(handler):
            handler.send_header('X-MBANI-Preview', 'synthetic')
            original(handler)
        server.RequestHandlerClass.end_headers = preview_headers
        print('Synthetic Studio preview: http://127.0.0.1:8001/#dashboard', flush=True)
        print('Real learner records are not used. Temporary data is removed when this process stops.', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()


if __name__ == '__main__':
    main()
