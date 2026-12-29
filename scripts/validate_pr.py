"""Local PR acceptance; no deployment or GitHub credentials required."""
from pathlib import Path
import argparse
import json
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browsers', nargs='+', choices=['chromium', 'firefox', 'webkit'], default=['chromium'])
    parser.add_argument('--suite', choices=['survey', 'full'], default='survey', help='Survey acceptance or all local engineering/offline regressions')
    parser.add_argument('--report-dir', default='artifacts/pr-check')
    parser.add_argument('--timeout', type=int, default=180, help='Timeout per process, seconds')
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error('--timeout must be positive')
    out = Path(args.report_dir)
    if not out.is_absolute():
        out = ROOT / out
    out.mkdir(parents=True, exist_ok=True)
    summary = out / 'results.json'
    results = []
    summary.write_text('[]\n', encoding='utf-8')
    cases = [('source-build', 'tests/test_site_corrections.py', None)]
    cases += [('defaults-' + browser, 'tests/test_survey_defaults_browser.py', browser) for browser in dict.fromkeys(args.browsers)]
    cases += [(name, 'tests/test_survey_' + name + '_browser.py', 'chromium') for name in ['conflicts', 'draft', 'journey']]
    if args.suite == 'full':
        cases += [('mobile-cards', 'tests/test_mobile_cards_browser.py', 'chromium')]
        cases += [('content-unit', 'tests/test_content_pipeline.py', None), ('content-browser', 'tests/test_content_browser.py', None)]
        cases += [('commercial-offer', 'tests/test_offer_browser.py', None), ('commercial-offer-print', 'tests/test_offer_print.py', None)]
        cases += [('ci-release', 'tests/test_ci_release.py', None)]
        cases += [('previous-candidates', 'tests/test_fetch_previous.py', None)]
        cases += [('publication-check', 'tests/test_verify_publication.py', None)]
        cases += [('cache-rollback', 'tests/test_cache_rollback_browser.py', 'chromium')]
        cases += [('cache-activation-navigation', 'tests/test_cache_activation_navigation_browser.py', 'chromium')]
        cases += [('worker-upgrade', 'tests/test_worker_upgrade_browser.py', 'chromium')]
        cases += [('release-metadata', 'tests/test_release_metadata.py', None), ('release-archive', 'tests/test_release.py', None), ('release-package', 'tests/test_prepare_pages.py', None), ('release-ui', 'tests/test_release_metadata_browser.py', None)]
        cases += [(name, 'tests/test_' + name + '_browser.py', 'chromium') for name in ['calculators', 'psychrometrics', 'hydronics', 'pipes', 'humidity', 'energy', 'pump', 'valve', 'offline']]
    for name, script, browser in cases:
        env = os.environ.copy()
        env.pop('BROWSER', None)
        # Acceptance must use this checkout, never an inherited production URL.
        env.pop('IMPUL_TEST_URL', None)
        if browser:
            env['BROWSER'] = browser
        command = [sys.executable, script]
        start = time.monotonic()
        timed_out = False
        try:
            proc = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=args.timeout)
            code, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
        except subprocess.TimeoutExpired as exc:
            timed_out = True
            code = 124
            def text(value):
                return value.decode('utf-8', errors='replace') if isinstance(value, bytes) else (value or '')
            stdout, stderr = text(exc.stdout), text(exc.stderr) + '\nProcess timeout\n'
        except OSError as exc:
            code, stdout, stderr = 127, '', str(exc)
        (out / (name + '.stdout.log')).write_text(stdout, encoding='utf-8')
        (out / (name + '.stderr.log')).write_text(stderr, encoding='utf-8')
        results.append({'name': name, 'command': command, 'browser': browser, 'exit_code': code, 'timeout': timed_out, 'elapsed_seconds': round(time.monotonic() - start, 3)})
        summary.write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(('PASS' if code == 0 else 'FAIL') + ': ' + name, flush=True)
        if code:
            print(stderr[-3000:], file=sys.stderr, flush=True)
            if name == 'source-build':
                break  # Never test a stale build after a failed source check.
    ok = len(results) == len(cases) and all(item['exit_code'] == 0 for item in results)
    print('Report:', summary, flush=True)
    return 0 if ok else 1

if __name__ == '__main__':
    raise SystemExit(main())
