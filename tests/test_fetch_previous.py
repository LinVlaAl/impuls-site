import io, json, sys, tempfile, unittest, zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import fetch_previous as fp
import test_ci_release
import ci_release

class ImportTests(unittest.TestCase):
    def setUp(self):
        fixture=test_ci_release.CandidateTests(); fixture.setUp(); self.addCleanup(fixture.doCleanups)
        self.base=fixture.base; self.root=fixture.root
        self.bundle=self.base/'prepared'; ci_release.prepare(self.root,self.bundle)
        self.out=self.base/'imported'
    def payload(self, alter=None, extra=None):
        files={p.relative_to(self.bundle).as_posix():p.read_bytes() for p in self.bundle.rglob('*') if p.is_file() and 'site' not in p.relative_to(self.bundle).parts}
        if alter: alter(files)
        if extra: files.update(extra)
        data=io.BytesIO()
        with zipfile.ZipFile(data,'w') as z:
            for k,v in files.items(): z.writestr(k,v)
        return data.getvalue()
    def test_roundtrip(self):
        report=fp.unpack(self.payload(),self.out)
        self.assertEqual(report['archives'],1)
        self.assertTrue((self.out/'archives/impuls-v2.zip').exists())
    def test_two_generation_chain(self):
        fp.unpack(self.payload(),self.out)
        (self.root/'release-info.json').write_text(json.dumps({'version':'v3','channel':'candidate'}))
        result=ci_release.prepare(self.root,self.base/'next',self.out/'archives')
        self.assertEqual(result['catalog_entries'],2)
    def reject(self, data):
        with self.assertRaises((ValueError, KeyError, zipfile.BadZipFile)):
            fp.unpack(data,self.out)
        self.assertFalse(self.out.exists())
    def test_traversal(self): self.reject(self.payload(extra={'../escape':b'no'}))
    def test_noncanonical(self): self.reject(self.payload(extra={'archives/./alias.zip':b'no'}))
    def test_absolute(self): self.reject(self.payload(extra={'/escape':b'no'}))
    def test_unexpected_member(self): self.reject(self.payload(extra={'source/secret':b'no'}))
    def test_backslash(self): self.reject(self.payload(extra={'archives\\x.zip':b'no'}))
    def test_corrupt_archive(self):
        self.reject(self.payload(lambda f:f.update({'archives/impuls-v2.zip':b'bad'})))
    def test_catalog_tamper(self):
        def change(f):
            c=json.loads(f['release-history.json']);c['releases'][0]['archive_sha256']='0'*64
            f['release-history.json']=json.dumps(c).encode()
        self.reject(self.payload(change))
    def test_candidate_tamper(self):
        def change(f):
            c=json.loads(f['candidate.json']);c['current_archive']='archives/absent.zip'
            f['candidate.json']=json.dumps(c).encode()
        self.reject(self.payload(change))
    def test_missing_catalog_member(self):
        self.reject(self.payload(lambda f:f.pop('archives/impuls-v2.zip')))
    def test_existing_output(self):
        self.out.mkdir();(self.out/'keep').write_text('kept')
        with self.assertRaises(ValueError):fp.unpack(self.payload(),self.out)
        self.assertEqual((self.out/'keep').read_text(),'kept')
    def test_duplicate_members(self):
        data=io.BytesIO(self.payload())
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            with zipfile.ZipFile(data,'a') as z:z.writestr('candidate.json','{}')
        self.reject(data.getvalue())

class DiscoveryTests(unittest.TestCase):
    def run_item(self,id=9,**kw):
        return dict({'id':id,'status':'completed','head_branch':'main','event':'push','head_repository':{'full_name':'owner/repo'}},**kw)
    def artifact(self,name='release-candidate-9-1',expired=False):return {'id':81,'name':name,'expired':expired}
    def discover(self,runs,artifacts):
        def get(path):
            return {'workflow_runs':runs} if '/workflows/' in path else {'total_count':len(artifacts),'artifacts':artifacts}
        return fp.find_previous('owner/repo',10,get)
    def test_latest_attempt(self):
        found=self.discover([self.run_item()], [self.artifact(),self.artifact('release-candidate-9-2')])
        self.assertEqual(found['name'],'release-candidate-9-2')
    def test_failed_deploy_still_has_candidate(self):
        self.assertIsNotNone(self.discover([self.run_item(conclusion='failure')],[self.artifact()]))
    def test_current_run_ignored(self): self.assertIsNone(self.discover([self.run_item(id=10)],[self.artifact()]))
    def test_foreign_repo_ignored(self): self.assertIsNone(self.discover([self.run_item(head_repository={'full_name':'other/repo'})],[self.artifact()]))
    def test_wrong_event_ignored(self):self.assertIsNone(self.discover([self.run_item(event='pull_request')],[self.artifact()]))
    def test_expired_fails(self):
        with self.assertRaises(ValueError):self.discover([self.run_item()],[self.artifact(expired=True)])
    def test_no_candidates(self): self.assertIsNone(self.discover([],[]))
    def test_incomplete_artifact_listing_fails(self):
        def get(path): return {'workflow_runs':[self.run_item()]} if '/workflows/' in path else {'total_count':101,'artifacts':[]}
        with self.assertRaises(ValueError):fp.find_previous('owner/repo',10,get)
    def test_search_limit_fails(self):
        with self.assertRaises(ValueError):fp.find_previous('owner/repo',10,lambda p:{'workflow_runs':[self.run_item(id=11)]*100},max_pages=1)
    def test_pagination(self):
        calls=[]
        def get(path):
            calls.append(path)
            if '/artifacts?' in path:return {'total_count':1,'artifacts':[self.artifact()]}
            return {'workflow_runs':[self.run_item(id=11)]*100 if '&page=1' in path else [self.run_item()]}
        self.assertIsNotNone(fp.find_previous('owner/repo',10,get));self.assertEqual(len(calls),3)

if __name__=='__main__':unittest.main()
