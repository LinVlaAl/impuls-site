"""Regression checks for isolated Pages packaging (stdlib only)."""
from pathlib import Path
import hashlib
import importlib.util
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('prepare_pages', Path(__file__).resolve().parents[1] / 'scripts/prepare_pages.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class PackagingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'repo'
        self.root.mkdir()
        self.out = self.root / '_site'
        html = b'<!doctype html><title>Test</title>'
        (self.root / 'index.html').write_bytes(html)
        version = hashlib.sha256(html).hexdigest()[:24]
        (self.root / 'sw.js').write_text("const CACHE = PREFIX + 'shell-" + version + "';")
        (self.root / 'brochures').mkdir()
        (self.root / 'brochures/ok.pdf').write_bytes(b'%PDF-1.4 test fixture')

    def test_only_public_files_and_rebuild_removes_stale_files(self):
        for name in ['docs/private.md', 'tests/a.py', '.github/workflows/deploy.yml', 'js/internal.js', 'brochures/note.txt', 'assets/private.txt', 'impulse-server.js', 'requirements-test.txt', 'secret.env']:
            p = self.root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('must not ship')
        (self.root / 'manifest.json').write_text('{}')
        (self.root / 'icon-192.png').write_bytes(b'image fixture')
        expected = ['.nojekyll', 'brochures/ok.pdf', 'icon-192.png', 'index.html', 'manifest.json', 'sw.js']
        self.assertEqual(module.prepare(self.root, self.out), expected)
        (self.out / 'obsolete.txt').write_text('old')
        self.assertEqual(module.prepare(self.root, self.out), expected)
        self.assertEqual((self.out / 'brochures/ok.pdf').read_bytes(), (self.root / 'brochures/ok.pdf').read_bytes())

    def test_stale_bundle_rejected_without_touching_existing_output(self):
        module.prepare(self.root, self.out)
        (self.root / 'index.html').write_text('changed')
        with self.assertRaisesRegex(ValueError, 'Stale bundle'):
            module.prepare(self.root, self.out)
        self.assertTrue((self.out / 'index.html').read_text().startswith('<!doctype'))

    def test_invalid_pdf_rejected(self):
        (self.root / 'brochures/ok.pdf').write_text('<html>404</html>')
        with self.assertRaisesRegex(ValueError, 'Invalid PDF'):
            module.prepare(self.root, self.out)

    def test_dangerous_output_rejected(self):
        for output in [self.root, self.root.parent, self.root / 'js', self.root / '_site/nested']:
            with self.subTest(output=output), self.assertRaises(ValueError):
                module.prepare(self.root, output)

    def test_symlinks_rejected(self):
        for rel in ['index.html', 'sw.js', 'brochures/ok.pdf']:
            p = self.root / rel
            data = p.read_bytes()
            target = self.root.parent / 'external'
            target.write_bytes(data)
            p.unlink()
            p.symlink_to(target)
            with self.subTest(rel=rel), self.assertRaises(ValueError):
                module.prepare(self.root, self.out)
            p.unlink()
            p.write_bytes(data)
        target = self.root.parent / 'target'
        target.mkdir()
        self.out.symlink_to(target)
        with self.assertRaises(ValueError):
            module.prepare(self.root, self.out)

    def test_missing_bundle_rejected(self):
        (self.root / 'index.html').unlink()
        with self.assertRaisesRegex(ValueError, 'Missing regular bundle'):
            module.prepare(self.root, self.out)

if __name__ == '__main__':
    unittest.main()
