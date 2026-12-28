"""Import the latest available candidate artifact; never claim it was deployed."""
from pathlib import Path, PurePosixPath
import argparse, io, json, os, re, shutil, tempfile, urllib.request, zipfile
from release import verify, digest, MAX_BYTES

class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith('https://'):
            raise ValueError('Artifact redirect must use HTTPS')
        result = super().redirect_request(req, fp, code, msg, headers, newurl)
        result.remove_header('Authorization')
        return result

def fetch(path, token, raw=False):
    base = os.environ.get('GITHUB_API_URL', 'https://api.github.com').rstrip('/')
    if not base.startswith('https://') or not path.startswith('/'):
        raise ValueError('Invalid API URL')
    req = urllib.request.Request(base + path, headers={
        'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28'})
    with urllib.request.build_opener(SafeRedirect()).open(req, timeout=60) as response:
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES: raise ValueError('API response too large')
    return data if raw else json.loads(data)

def find_previous(repo, current, get, workflow='deploy.yml', branch='main', max_pages=20):
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo):
        raise ValueError('Invalid repository')
    if not re.fullmatch(r'[A-Za-z0-9_.-]+', workflow) or branch != 'main':
        raise ValueError('Invalid workflow or branch')
    for page in range(1, max_pages+1):
        runs = get(f'/repos/{repo}/actions/workflows/{workflow}/runs?branch={branch}&per_page=100&page={page}')['workflow_runs']
        for run in sorted(runs, key=lambda x:int(x['id']), reverse=True):
            if int(run['id']) >= current or run['status'] != 'completed': continue
            if run['head_branch'] != branch or run['event'] not in ('push','workflow_dispatch'): continue
            if run['head_repository']['full_name'].lower() != repo.lower(): continue
            data = get(f"/repos/{repo}/actions/runs/{run['id']}/artifacts?per_page=100")
            if data['total_count'] > 100: raise ValueError('Too many run artifacts; refusing incomplete lookup')
            candidates = []
            for item in data['artifacts']:
                match = re.fullmatch(r'release-candidate-' + str(run['id']) + r'-(\d+)', item['name'])
                if match: candidates.append((int(match[1]), item))
            if candidates:
                item = max(candidates, key=lambda x:x[0])[1]
                if item['expired']: raise ValueError('Latest candidate expired; restore archive backup explicitly')
                return item
        if len(runs) < 100: return None
    raise ValueError('Run search limit reached; refusing an incomplete history')

def unpack(data, output):
    output = Path(output).absolute()
    if output.exists() or output.is_symlink(): raise ValueError('Output already exists')
    if any(p.is_symlink() for p in output.parents): raise ValueError('Symlinked output parent')
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix='.previous-', dir=output.parent))
    try:
        archives = staging/'archives'; archives.mkdir()
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            names = z.namelist()
            if len(names) != len(set(names)): raise ValueError('Duplicate artifact members')
            if sum(i.file_size for i in z.infolist()) > MAX_BYTES: raise ValueError('Artifact too large')
            allowed = {'candidate.json','release-history.json'}
            for info in z.infolist():
                name=info.filename; p=PurePosixPath(name)
                if name in ('archives/',): continue
                if '..' in p.parts or p.is_absolute() or '\\' in name or p.as_posix() != name: raise ValueError('Unsafe member')
                if name not in allowed and not (len(p.parts)==2 and p.parts[0]=='archives' and p.suffix=='.zip'):
                    raise ValueError('Unexpected artifact member: '+name)
                if info.is_dir(): raise ValueError('Unexpected directory')
                (staging/name).write_bytes(z.read(info))
        candidate=json.loads((staging/'candidate.json').read_text())
        catalog=json.loads((staging/'release-history.json').read_text())
        entries=catalog['releases']; found={}; versions=set()
        for path in archives.glob('*.zip'):
            meta=verify(path)
            if meta['version'] in versions: raise ValueError('Duplicate archive version')
            versions.add(meta['version'])
            found[path.name]={'version':meta['version'],'archive':path.name,
                'site_html_sha256':meta['site_html_sha256'],'archive_sha256':digest(path.read_bytes())}
        if not found or len(entries)!=len(found) or {e['archive'] for e in entries}!=set(found):
            raise ValueError('Catalog membership mismatch')
        if any(e != found[e['archive']] for e in entries): raise ValueError('Catalog checksum mismatch')
        current=candidate['current_archive']
        if current not in ['archives/'+n for n in found]: raise ValueError('Current archive missing')
        entry=found[PurePosixPath(current).name]
        if candidate['version']!=entry['version'] or candidate['current_archive_sha256']!=entry['archive_sha256'] or candidate['site_html_sha256']!=entry['site_html_sha256']:
            raise ValueError('Candidate mismatch')
        if candidate['status']!='prepared-not-deployed' or candidate['catalog_entries']!=len(found):
            raise ValueError('Invalid candidate receipt')
        report={'schema':1,'archives':len(found),'version':candidate['version'],
                'scope':'Candidate artifacts, not deployment history; checksums are not signatures'}
        (staging/'import.json').write_text(json.dumps(report,indent=2)+'\n')
        staging.rename(output)
        return report
    finally:
        if staging.exists(): shutil.rmtree(staging)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',required=True); p.add_argument('--allow-bootstrap',action='store_true')
    args=p.parse_args()
    try:
        token=os.environ['GH_TOKEN']; repo=os.environ['GITHUB_REPOSITORY']; current=int(os.environ['GITHUB_RUN_ID'])
        item=find_previous(repo,current,lambda path:fetch(path,token))
        if item is None:
            if not args.allow_bootstrap: raise ValueError('No previous candidate; explicit bootstrap required')
            output=Path(args.output).absolute()
            if output.exists() or output.is_symlink() or any(x.is_symlink() for x in output.parents): raise ValueError('Unsafe bootstrap output')
            (output/'archives').mkdir(parents=True)
            report={'schema':1,'archives':0,'status':'explicit-bootstrap-not-deployed'}
            (output/'import.json').write_text(json.dumps(report)+'\n')
        else:
            report=unpack(fetch(f"/repos/{repo}/actions/artifacts/{int(item['id'])}/zip",token,True),args.output)
            report['artifact_id']=item['id']
        print(json.dumps(report,ensure_ascii=False,indent=2))
    except Exception as exc:
        # Do not print network exception objects or token-bearing URLs.
        message=str(exc) if isinstance(exc,(ValueError,KeyError)) else type(exc).__name__
        p.exit(1,'Previous candidate import failed: '+message+'\n')
if __name__=='__main__': main()
