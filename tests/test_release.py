import importlib.util, json, tempfile, unittest, zipfile
from pathlib import Path
spec=importlib.util.spec_from_file_location('release',Path(__file__).resolve().parents[1]/'scripts/release.py')
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
class ReleaseTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name); self.arc=self.root/'release.zip'; self.target=self.root/'restored'
  self.files={'site/index.html':b'new html','site/sw.js':b'worker','site/brochures/example.pdf':b'%PDF-test','source/build.py':b'# source','source/scripts/prepare_pages.py':b'# source'}
  self.write()
 def write(self,extra=None,change=None):
  meta={'schema':1,'version':'test-1','site_html_sha256':m.digest(self.files['site/index.html']),'files':{n:{'bytes':len(b),'sha256':m.digest(b)} for n,b in self.files.items()}}
  with zipfile.ZipFile(self.arc,'w') as z:
   for n,b in self.files.items(): z.writestr(n,change if change is not None and n=='site/index.html' else b)
   z.writestr('release.json',json.dumps(meta))
   if extra: z.writestr(extra,b'unexpected')
 def test_valid(self): self.assertEqual(m.verify(self.arc)['version'],'test-1')
 def test_corruption(self):
  self.write(change=b'changed')
  with self.assertRaises(ValueError): m.verify(self.arc)
 def test_traversal(self):
  self.write(extra='site/../../escape')
  with self.assertRaises(ValueError): m.verify(self.arc)
 def test_unlisted(self):
  self.write(extra='source/extra.py')
  with self.assertRaises(ValueError): m.verify(self.arc)
 def test_restore_and_preserve_previous(self):
  self.target.mkdir(); (self.target/'index.html').write_bytes(b'old')
  result=m.restore(self.arc,self.target,True)
  self.assertEqual((self.target/'index.html').read_bytes(),b'new html')
  self.assertEqual((Path(result['previous_directory'])/'index.html').read_bytes(),b'old')
  self.assertFalse((self.target/'source').exists())
 def test_requires_confirmation(self):
  self.target.mkdir()
  with self.assertRaises(ValueError): m.restore(self.arc,self.target)
 def test_bad_archive_preserves_target(self):
  self.target.mkdir(); (self.target/'keep').write_bytes(b'keep'); self.write(change=b'changed')
  with self.assertRaises(ValueError): m.restore(self.arc,self.target,True)
  self.assertEqual((self.target/'keep').read_bytes(),b'keep')
 def test_symlink(self):
  dest=self.root/'dest'; dest.mkdir(); self.target.symlink_to(dest)
  with self.assertRaises(ValueError): m.restore(self.arc,self.target,True)
 def test_root_protected(self):
  with self.assertRaises(ValueError): m.restore(self.arc,m.ROOT,True)
 def test_duplicate(self):
  import warnings
  with warnings.catch_warnings():
   warnings.simplefilter('ignore')
   with zipfile.ZipFile(self.arc,'a') as z: z.writestr('site/index.html',b'x')
  with self.assertRaises(ValueError): m.verify(self.arc)
if __name__=='__main__': unittest.main()
