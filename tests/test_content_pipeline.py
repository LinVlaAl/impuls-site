from pathlib import Path
import sys, tempfile, shutil, unittest, json, importlib.util
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import content_pipeline as cp
spec=importlib.util.spec_from_file_location('prepare',ROOT/'scripts/prepare_pages.py');prepare=importlib.util.module_from_spec(spec);spec.loader.exec_module(prepare)
class ContentTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'source'
  shutil.copytree(ROOT,self.root,ignore=shutil.ignore_patterns('.git','_site','artifacts','__pycache__'))
 def tearDown(self):self.tmp.cleanup()
 def test_insertion_does_not_change_embedded_print_markup(self):
  source="<html><head></head><body><script>var printHtml='</body></html>';</script></body></html>"
  result=cp.insert_before_last(source,'</body>','<aside>EXTRA</aside>')
  self.assertIn("var printHtml='</body></html>';",result)
  self.assertEqual(result.count('<aside>EXTRA</aside>'),1)
 def test_registry_unique_existing(self):
  reg=cp.document_registry(self.root)
  self.assertEqual(len(reg['models']),29)
  self.assertEqual(len({m['id'] for m in reg['models']}),29)
  for m in reg['models']:self.assertTrue((self.root/m['brochure']).is_file())
 def test_automatic_document_and_packaging(self):
  path=self.root/'downloads/ir-12/manual.pdf';path.write_bytes(b'%PDF-1.4 supplied test fixture')
  reg=cp.document_registry(self.root);model=next(m for m in reg['models'] if m['id']=='ir-12')
  self.assertIn('downloads/ir-12/manual.pdf',[f['path'] for f in model['files']])
  rendered=cp.render_docs((self.root/'index.html').read_text(),self.root,reg)
  self.assertIn('href="downloads/ir-12/manual.pdf"',rendered)
  (self.root/'downloads/ir-12/private.py').write_text('private')
  out=Path(self.tmp.name)/'public';prepare.prepare(self.root,out)
  self.assertTrue((out/'downloads/ir-12/manual.pdf').exists());self.assertFalse((out/'downloads/ir-12/private.py').exists())
 def test_invalid_pdf_rejected(self):
  (self.root/'downloads/ir-12/manual.pdf').write_text('<html>Not PDF</html>')
  with self.assertRaises(ValueError):cp.document_registry(self.root)
 def test_symlink_rejected(self):
  p=self.root/'downloads/ir-12/manual.pdf';p.symlink_to(self.root/'brochures/impuls_ir12_brochure.pdf')
  with self.assertRaises(ValueError):cp.document_registry(self.root)
 def test_traversal_rejected(self):
  with self.assertRaises(ValueError):cp.check_file(self.root,'../private.pdf')
 def article(self,**changes):
  d=dict(title='Новая статья',date='2026-12-25',summary='Краткое описание',body=['Текст статьи'],tags=['практика'],draft=False);d.update(changes)
  p=self.root/'content/journal/new-article.json';p.write_text(json.dumps(d,ensure_ascii=False));return p
 def test_article_added_and_escaped(self):
  self.article(title='<script>alert(1)</script>',body=['<img onerror=alert(1)>'])
  text=cp.render_journal((self.root/'index.html').read_text(),self.root)
  self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;',text);self.assertNotIn('<img onerror=alert(1)>',text)
  self.assertIn('id="article-new-article"',text)
 def test_draft_hidden(self):
  self.article(draft=True);self.assertFalse(any(d['slug']=='new-article' for d in cp.journal_entries(self.root)))
 def test_invalid_date_rejected(self):
  self.article(date='2026-13-45')
  with self.assertRaises(ValueError):cp.journal_entries(self.root)
 def test_absent_files_not_links(self):
  reg=cp.document_registry(self.root);text=cp.render_docs((self.root/'index.html').read_text(),self.root,reg)
  self.assertNotIn('href="downloads/ir-12/manual.pdf"',text)
  self.assertIn('Файл пока не добавлен',text)
if __name__=='__main__':unittest.main()
