import hashlib, importlib.util, json, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import ci_release

class CandidateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name); self.root = self.base / 'source'; self.root.mkdir()
        (self.root / 'scripts').mkdir()
        src = Path(__file__).resolve().parents[1]
        (self.root/'scripts/prepare_pages.py').write_bytes((src/'scripts/prepare_pages.py').read_bytes())
        (self.root/'release-info.json').write_text(json.dumps({'version':'v2','channel':'candidate'}))
        (self.root/'build.py').write_text("from pathlib import Path\nimport hashlib\nb=b'<html>fixture</html>'\nPath('index.html').write_bytes(b)\nPath('sw.js').write_text(\"const PREFIX = 'test-'; const CACHE = PREFIX + 'shell-\" + hashlib.sha256(b).hexdigest()[:24] + \"';\")\n")
        self.out = self.base / 'bundle'
    def test_real_source_artifacts_output(self):
        output = Path(__file__).resolve().parents[1] / 'artifacts' / 'ci-unit-nested'
        self.assertFalse(output.exists())
        import shutil
        self.addCleanup(lambda: shutil.rmtree(output, ignore_errors=True))
        result=ci_release.prepare(self.root, output)
        self.assertTrue((output/'site/index.html').is_file())
        self.assertEqual(result['status'],'prepared-not-deployed')

    def test_roundtrip(self):
        result = ci_release.prepare(self.root, self.out, commit='a'*40)
        self.assertEqual(result['status'], 'prepared-not-deployed')
        self.assertEqual(result['source_commit'], 'a'*40)
        self.assertEqual((self.out/'site/index.html').read_bytes(), b'<html>fixture</html>')
        self.assertFalse((self.out/'site/build.py').exists())
        cat=json.loads((self.out/'release-history.json').read_text())
        self.assertEqual(cat['releases'][0]['version'],'v2')
    def test_older_archives(self):
        old=self.base/'old'; old.mkdir()
        (self.root/'release-info.json').write_text(json.dumps({'version':'v1','channel':'candidate'}))
        ci_release.create(self.root,old/'v1.zip','v1')
        (self.root/'release-info.json').write_text(json.dumps({'version':'v2','channel':'candidate'}))
        self.assertEqual(ci_release.prepare(self.root,self.out,old)['catalog_entries'],2)
    def test_duplicate_current(self):
        old=self.base/'old';old.mkdir();ci_release.create(self.root,old/'v2.zip','v2')
        with self.assertRaises(ValueError): ci_release.prepare(self.root,self.out,old)
        self.assertFalse(self.out.exists())
    def test_existing_output_preserved(self):
        self.out.mkdir();(self.out/'keep').write_text('unchanged')
        with self.assertRaises(ValueError): ci_release.prepare(self.root,self.out)
        self.assertEqual((self.out/'keep').read_text(),'unchanged')
    def test_invalid_commit(self):
        with self.assertRaises(ValueError): ci_release.prepare(self.root,self.out,commit='not-a-commit')
        self.assertFalse(self.out.exists())
    def test_corrupt_previous(self):
        old=self.base/'old';old.mkdir();(old/'bad.zip').write_bytes(b'bad')
        with self.assertRaises(Exception): ci_release.prepare(self.root,self.out,old)
        self.assertFalse(self.out.exists())
    def test_failure_removes_staging(self):
        with patch.object(ci_release,'history',side_effect=ValueError('forced failure')):
            with self.assertRaises(ValueError): ci_release.prepare(self.root,self.out)
        self.assertFalse(self.out.exists());self.assertEqual(list(self.base.glob('.ci-release-*')),[])
    def test_symlink_output(self):
        self.out.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError): ci_release.prepare(self.root,self.out)
    def test_source_output_forbidden(self):
        with self.assertRaises(ValueError): ci_release.prepare(self.root,self.root/'html')
    def test_symlink_parent(self):
        link=self.base/'link';link.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError): ci_release.prepare(self.root,link/'new')

class WorkflowTests(unittest.TestCase):
    def test_deploy_gate_and_isolated_artifact(self):
        root=Path(__file__).resolve().parents[1]
        text=(root/'.github/workflows/deploy.yml').read_text()
        self.assertIn('needs: build',text)
        self.assertIn('--suite full --browsers chromium firefox webkit',text)
        self.assertIn('path: artifacts/release/site',text)
        self.assertNotIn('path: .\n',text)
        self.assertNotIn('continue-on-error',text)
        self.assertLess(text.index('Full acceptance gate'), text.index('Prepare archive'))
    def test_validation_workflow_present(self):
        text=(Path(__file__).resolve().parents[1]/'.github/workflows/validate.yml').read_text()
        self.assertIn('pull_request:',text)
        self.assertIn('contents: read',text)

if __name__ == '__main__': unittest.main()
