from pathlib import Path
import copy, importlib.util, json, sys, tempfile, unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import release_metadata as m
spec=importlib.util.spec_from_file_location('release',ROOT/'scripts/release.py'); rel=importlib.util.module_from_spec(spec);spec.loader.exec_module(rel)
class Metadata(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name)
  self.info=json.loads((ROOT/'release-info.json').read_text());self.save()
 def tearDown(self):self.t.cleanup()
 def save(self):(self.root/'release-info.json').write_text(json.dumps(self.info))
 def test_valid(self):self.assertEqual(m.load_info(self.root)['version'],self.info['version'])
 def test_repeatable(self):self.assertEqual(m.inject_release('<body></body>',self.root),m.inject_release('<body></body>',self.root))
 def test_content_changes_id(self):self.assertNotEqual(m.inject_release('<body>a</body>',self.root),m.inject_release('<body>b</body>',self.root))
 def test_escape_notes(self):
  self.info['history'][0]['notes']=['<script>unsafe</script>'];self.save()
  out=m.inject_release('<body></body>',self.root);self.assertNotIn('<script>unsafe',out);self.assertIn('&lt;script&gt;',out)
 def test_bad_version(self):
  self.info['version']='bad version';self.save()
  with self.assertRaises(ValueError):m.load_info(self.root)
 def test_duplicate_history(self):
  self.info['history'].append(copy.deepcopy(self.info['history'][0]));self.save()
  with self.assertRaises(ValueError):m.load_info(self.root)
 def test_mismatch_history(self):
  self.info['version']='another-version';self.save()
  with self.assertRaises(ValueError):m.load_info(self.root)
 def test_double_inject(self):
  with self.assertRaises(ValueError):m.inject_release(m.inject_release('<body></body>',self.root),self.root)
 def test_missing_body(self):
  with self.assertRaises(ValueError):m.inject_release('<html>',self.root)
 def test_archive_version_mismatch(self):
  with self.assertRaises(ValueError):rel.create(self.root,self.root/'wrong.zip','wrong-version')
 def test_empty_catalog_preserves_output(self):
  out=self.root/'history.json';out.write_text('keep')
  with self.assertRaises(ValueError):rel.history(self.root,out)
  self.assertEqual(out.read_text(),'keep')
 def test_catalog_success(self):
  (self.root/'one.zip').write_bytes(b'zip')
  with patch.object(rel,'verify',return_value={'version':'v1','site_html_sha256':'abc'}):
   result=rel.history(self.root,self.root/'history.json')
  self.assertEqual(len(result['releases']),1);self.assertEqual(result['releases'][0]['version'],'v1')
 def test_catalog_duplicate_atomic(self):
  for n in ('one.zip','two.zip'):(self.root/n).write_bytes(b'zip')
  out=self.root/'history.json';out.write_text('keep')
  with patch.object(rel,'verify',return_value={'version':'v1','site_html_sha256':'abc'}):
   with self.assertRaises(ValueError):rel.history(self.root,out)
  self.assertEqual(out.read_text(),'keep')
 def test_corrupt_catalog_atomic(self):
  (self.root/'bad.zip').write_bytes(b'not a zip');out=self.root/'history.json';out.write_text('keep')
  import zipfile
  with self.assertRaises(zipfile.BadZipFile):rel.history(self.root,out)
  self.assertEqual(out.read_text(),'keep')
if __name__=='__main__':unittest.main()
