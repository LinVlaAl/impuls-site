from pathlib import Path
import sys, tempfile, json, unittest, urllib.parse, threading, functools
from unittest.mock import patch
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import verify_publication as v
class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name)
        self.arc=self.p/'release.zip';self.arc.write_bytes(b'archive')
        self.files={'index.html':b'html','sw.js':b'worker','brochures/a b.pdf':b'%PDF-test'}
        self.meta={'version':'v1','site_html_sha256':v.digest(b'html'),'files':{'site/'+n:{'bytes':len(d),'sha256':v.digest(d)} for n,d in self.files.items()}}
        self.receipt={'schema':1,'version':'v1','status':'prepared-not-deployed','site_html_sha256':self.meta['site_html_sha256'],'current_archive_sha256':v.digest(b'archive'),'public_file_count':3}
        self.cp=self.p/'candidate.json';self.save()
        self.patch=patch.object(v,'verify',return_value=self.meta);self.patch.start();self.addCleanup(self.patch.stop)
    def save(self): self.cp.write_text(json.dumps(self.receipt))
    def fetch(self,url,size,timeout):
        u=urllib.parse.urlsplit(url);name=urllib.parse.unquote(u.path).removeprefix('/site/')
        self.assertIn('impuls_verify=',u.query);return self.files[name]
    def check(self,**kw): return v.check(self.arc,self.cp,'https://example.test/site/',fetch=self.fetch,**kw)
    def test_match(self):
        r=self.check();self.assertEqual(r['status'],'observed-match');self.assertEqual(r['checked_files'],3)
    def test_stale(self):
        self.files['sw.js']=b'stale!';r=self.check();self.assertEqual(r['status'],'failed');self.assertEqual(r['failures'][0]['file'],'sw.js')
    def test_network_failure(self):
        with patch.object(self,'fetch',side_effect=TimeoutError): self.assertEqual(len(self.check()['failures']),3)
    def test_wrong_version(self):
        self.receipt['version']='v2';self.save()
        with self.assertRaises(ValueError):self.check()
    def test_wrong_archive(self):
        self.arc.write_bytes(b'changed')
        with self.assertRaises(ValueError):self.check()
    def test_wrong_html(self):
        self.receipt['site_html_sha256']='bad';self.save()
        with self.assertRaises(ValueError):self.check()
    def test_wrong_count(self):
        self.receipt['public_file_count']=1;self.save()
        with self.assertRaises(ValueError):self.check()
    def test_wrong_status(self):
        self.receipt['status']='deployed';self.save()
        with self.assertRaises(ValueError):self.check()
    def test_timeout(self):
        with self.assertRaises(ValueError):self.check(timeout=0)
    def test_url_rules(self):
        for url in ['http://example.test/','https://u:p@example.test/','https://example.test/?a=1','https://example.test/#x','https://example.test/a/../b','https://example.test/%2e%2e/b','https://example.test/a//b','file:///tmp/x','https://example.test:bad/']:
            with self.subTest(url=url),self.assertRaises(ValueError):v.base_url(url)
    def test_local_explicit(self):
        self.assertEqual(v.base_url('http://127.0.0.1:8000',True),'http://127.0.0.1:8000/')
        with self.assertRaises(ValueError):v.base_url('http://127.0.0.1/')
        with self.assertRaises(ValueError):v.base_url('http://example.test/',True)
    def test_redirect_denied(self):
        with self.assertRaises(ValueError):v.NoRedirect().redirect_request(None,None,302,'',{},'https://else.test/')
    def test_report(self):
        dest=self.p/'logs/r.json';v.write_report(dest,self.check());self.assertEqual(json.loads(dest.read_text())['status'],'observed-match')
    def test_real_http(self):
        folder=self.p/'site';folder.mkdir()
        for n,d in self.files.items():
            p=folder/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(d)
        class Quiet(SimpleHTTPRequestHandler):
            def log_message(self,*a):pass
        server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(self.p)))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            url='http://127.0.0.1:'+str(server.server_port)+'/site/'
            self.assertEqual(v.check(self.arc,self.cp,url,True)['status'],'observed-match')
            (folder/'sw.js').write_bytes(b'stale!')
            self.assertEqual(v.check(self.arc,self.cp,url,True)['status'],'failed')
        finally:server.shutdown();server.server_close();thread.join()
    def test_workflow(self):
        s=(Path(__file__).resolve().parents[1]/'.github/workflows/deploy.yml').read_text()
        self.assertIn('needs: [build, deploy]',s);self.assertIn('scripts/verify_publication.py',s)
        self.assertIn('name: release-candidate-${{ github.run_id }}-${{ github.run_attempt }}',s)
        self.assertIn('publication-check-${{ github.run_id }}-${{ github.run_attempt }}',s)
if __name__=='__main__':unittest.main()
