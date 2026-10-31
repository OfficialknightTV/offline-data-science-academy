"""Serve an isolated, disposable Studio learner for the connected browser checks."""
from pathlib import Path
import os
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
        connection.commit()
        connection.close()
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
