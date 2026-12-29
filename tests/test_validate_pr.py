"""Dependency-free integration tests for the acceptance runner itself."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

RUNNER = Path(__file__).resolve().parents[1] / 'scripts' / 'validate_pr.py'

class RunnerTests(unittest.TestCase):
    def run_fixture(self, *, source='pass', browser='pass', extra=()):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'scripts').mkdir()
            (root / 'tests').mkdir()
            shutil.copyfile(RUNNER, root / 'scripts' / 'validate_pr.py')
            names = ['site_corrections', 'survey_defaults_browser', 'survey_conflicts_browser', 'survey_draft_browser', 'survey_journey_browser', 'content_pipeline', 'content_browser', 'offer_browser', 'offer_print', 'cache_activation_navigation_browser', 'worker_upgrade_browser', 'mobile_cards_browser']
            names += [n + '_browser' for n in ['calculators','psychrometrics','hydronics','pipes','humidity','energy','pump','valve','offline','cache_rollback']]
            names += ['ci_release','fetch_previous','verify_publication','release_metadata','release','prepare_pages','release_metadata_browser']
            for name in names:
                code = source if name == 'site_corrections' else browser
                check = "import os\nassert 'IMPUL_TEST_URL' not in os.environ\n"
                if name in ['site_corrections','content_pipeline','content_browser','offer_browser','offer_print','ci_release','fetch_previous','verify_publication','release_metadata','release','prepare_pages','release_metadata_browser']:
                    check += "assert 'BROWSER' not in os.environ\n"
                elif name == 'survey_defaults_browser':
                    check += "assert os.environ['BROWSER'] in ['chromium','firefox','webkit']\n"
                else:
                    check += "assert os.environ['BROWSER'] == 'chromium'\n"
                (root / 'tests' / ('test_' + name + '.py')).write_text(check + code + '\n')
            env = dict(os.environ, IMPUL_TEST_URL='https://invalid.example/production', BROWSER='untrusted')
            result = subprocess.run([sys.executable, str(root / 'scripts' / 'validate_pr.py'), *extra], cwd=root, env=env, capture_output=True, text=True, timeout=30)
            path = root / 'artifacts' / 'pr-check' / 'results.json'
            rows = json.loads(path.read_text()) if path.exists() else []
            if rows:
                for row in rows:
                    for stream in ['stdout','stderr']:
                        self.assertTrue((path.parent / (row['name'] + '.' + stream + '.log')).is_file())
            return result, rows

    def test_default_suite_is_local(self):
        p, rows = self.run_fixture()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(len(rows), 5)

    def test_full_suite_deduplicates_browsers(self):
        p, rows = self.run_fixture(extra=['--suite','full','--browsers','chromium','firefox','webkit','chromium'])
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(len(rows), 31)
        self.assertEqual(len({r['name'] for r in rows}), 31)

    def test_build_failure_stops_browser_tests(self):
        p, rows = self.run_fixture(source='raise SystemExit(7)', extra=['--suite','full'])
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual([r['name'] for r in rows], ['source-build'])
        self.assertEqual(rows[0]['exit_code'], 7)

    def test_browser_failure_is_reported_and_remaining_cases_run(self):
        p, rows = self.run_fixture(browser='raise SystemExit(9)')
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(r['exit_code'] == 9 for r in rows[1:]))

    def test_timeout_stops_build(self):
        p, rows = self.run_fixture(source='import time; time.sleep(20)', extra=['--timeout','1'])
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]['timeout'])
        self.assertEqual(rows[0]['exit_code'], 124)

    def test_rejects_nonpositive_timeout(self):
        p, rows = self.run_fixture(extra=['--timeout','0'])
        self.assertEqual(p.returncode, 2)
        self.assertEqual(rows, [])

if __name__ == '__main__':
    unittest.main()
