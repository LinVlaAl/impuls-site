"""Read-only byte-for-byte publication check against a verified candidate archive."""
from pathlib import Path, PurePosixPath
import argparse, json, os, re, tempfile, urllib.request, urllib.parse, ipaddress
from release import verify, digest

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Publication redirects are forbidden')

def base_url(value, allow_local_http=False):
    u=urllib.parse.urlsplit(value)
    if u.username or u.password or u.query or u.fragment or not u.hostname:
        raise ValueError('Expected a publication base URL without credentials, query or fragment')
    local=False
    try: local=ipaddress.ip_address(u.hostname).is_loopback
    except ValueError: pass
    if u.scheme!='https' and not (allow_local_http and u.scheme=='http' and local):
        raise ValueError('HTTPS required; HTTP is allowed only for explicit loopback tests')
    u.port
    path=urllib.parse.unquote(u.path)
    if any(p in ('.','..') for p in path.split('/')) or '\\' in path or '//' in path:
        raise ValueError('Noncanonical base path')
    return value.rstrip('/')+'/'

def download(url, expected_size, timeout):
    req=urllib.request.Request(url,headers={'Cache-Control':'no-cache','Pragma':'no-cache','Accept-Encoding':'identity','User-Agent':'impuls-publication-verifier/1'})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=timeout) as response:
        if response.status!=200: raise ValueError('Expected HTTP 200')
        if response.geturl()!=url: raise ValueError('Unexpected effective URL')
        if response.headers.get('Content-Encoding','identity').lower() not in ('identity',''): raise ValueError('Unexpected content encoding')
        data=response.read(expected_size+1)
    if len(data)!=expected_size: raise ValueError('Published byte count mismatch')
    return data

def check(archive, candidate, url, allow_local_http=False, timeout=20, fetch=download):
    base=base_url(url,allow_local_http)
    if timeout<=0: raise ValueError('Timeout must be positive')
    meta=verify(archive)
    receipt=json.loads(Path(candidate).read_text(encoding='utf-8'))
    if receipt.get('schema')!=1 or receipt.get('status')!='prepared-not-deployed': raise ValueError('Invalid candidate receipt')
    if receipt.get('version')!=meta['version'] or receipt.get('site_html_sha256')!=meta['site_html_sha256']: raise ValueError('Candidate metadata mismatch')
    if receipt.get('current_archive_sha256')!=digest(Path(archive).read_bytes()): raise ValueError('Candidate archive mismatch')
    files={name[5:]:item for name,item in meta['files'].items() if name.startswith('site/')}
    if receipt.get('public_file_count')!=len(files): raise ValueError('Candidate file count mismatch')
    report={'schema':1,'version':meta['version'],'base_url':base,'status':'failed','checked_files':0,'failures':[],
        'notice':'Observed HTTP bytes only; not a signature, deployment attestation, cache migration or browser acceptance.'}
    for name,item in sorted(files.items()):
        try:
            if PurePosixPath(name).as_posix()!=name or name.startswith('/') or '..' in PurePosixPath(name).parts: raise ValueError('Unsafe public path')
            target=base+urllib.parse.quote(name,safe='/')+'?impuls_verify='+item['sha256']
            data=fetch(target,item['bytes'],timeout)
            if len(data)!=item['bytes'] or digest(data)!=item['sha256']: raise ValueError('Published content mismatch')
            report['checked_files']+=1
        except Exception as exc:
            report['failures'].append({'file':name,'error':type(exc).__name__})
    if not report['failures']: report['status']='observed-match'
    return report

def write_report(path, report):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix='.publication-',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f: json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle',required=True);p.add_argument('--url',required=True);p.add_argument('--report',required=True)
    p.add_argument('--allow-local-http',action='store_true');p.add_argument('--timeout',type=int,default=20)
    a=p.parse_args()
    try:
        bundle=Path(a.bundle);receipt=json.loads((bundle/'candidate.json').read_text())
        name=receipt['current_archive'];parts=PurePosixPath(name)
        if len(parts.parts)!=2 or parts.parts[0]!='archives' or parts.suffix!='.zip' or parts.as_posix()!=name or '..' in parts.parts or '\\' in name: raise ValueError('Unsafe candidate archive path')
        report=check(bundle/name,bundle/'candidate.json',a.url,a.allow_local_http,a.timeout)
    except Exception as exc:
        report={'schema':1,'status':'failed','checked_files':0,'failures':[{'file':None,'error':type(exc).__name__}]}
    write_report(a.report,report)
    print(json.dumps(report,ensure_ascii=False))
    return 0 if report['status']=='observed-match' else 1
if __name__=='__main__': raise SystemExit(main())
