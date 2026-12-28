"""Versioned local release archives. Integrity checks are NOT a digital signature."""
from pathlib import Path, PurePosixPath
import argparse, hashlib, importlib.util, json, os, re, shutil, stat, subprocess, sys, tempfile, zipfile
ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 512 * 1024 * 1024

def digest(data):
    return hashlib.sha256(data).hexdigest()

def create(root, archive, version):
    root, archive = Path(root).resolve(), Path(archive).absolute()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,79}', version):
        raise ValueError('Invalid version')
    if archive.exists():
        raise ValueError('Archive already exists; choose a new version/path')
    config = root / 'release-info.json'
    if config.exists() and json.loads(config.read_text(encoding='utf-8')).get('version') != version:
        raise ValueError('Archive version must match release-info.json')
    subprocess.run([sys.executable, 'build.py'], cwd=root, check=True, stdout=subprocess.PIPE)
    spec = importlib.util.spec_from_file_location('prepare_release', root / 'scripts/prepare_pages.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    module.prepare(root, root / '_site')
    payload = {}
    for p in (root / '_site').rglob('*'):
        if p.is_file(): payload['site/' + p.relative_to(root / '_site').as_posix()] = p.read_bytes()
    allowed_dirs = {'html', 'css', 'js', 'assets', 'brochures', 'scripts', 'tests', 'docs', '.github'}
    allowed_files = {'README.md', '.gitignore', 'release-info.json', 'parts-manifest.json', 'requirements-test.txt', 'index.html', 'sw.js'}
    for p in root.rglob('*'):
        rel = p.relative_to(root)
        if rel.parts[0] not in allowed_dirs and rel.as_posix() not in allowed_files and not (len(rel.parts) == 1 and p.suffix == '.py'): continue
        if '__pycache__' in rel.parts or p.suffix == '.pyc': continue
        if p.is_symlink(): raise ValueError('Source symlink forbidden: ' + str(rel))
        if p.is_file(): payload['source/' + rel.as_posix()] = p.read_bytes()
    meta = {'schema': 1, 'version': version, 'site_html_sha256': digest(payload['site/index.html']), 'files': {n: {'bytes': len(b), 'sha256': digest(b)} for n,b in sorted(payload.items())}, 'scope': 'Local candidate; not a production deployment', 'integrity_notice': 'Checksums detect corruption, not malicious replacement of archive and manifest.'}
    archive.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.release-', dir=archive.parent); os.close(fd)
    try:
        with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as z:
            for name,data in sorted(payload.items()): z.writestr(name,data)
            z.writestr('release.json', json.dumps(meta, ensure_ascii=False, indent=2))
        verify(tmp)
        os.replace(tmp,archive)
    finally:
        if Path(tmp).exists(): Path(tmp).unlink()
    return meta

def verify(archive):
    with zipfile.ZipFile(archive) as z:
        infos=z.infolist(); names=[i.filename for i in infos]
        if len(infos)>10000 or len(names)!=len(set(names)): raise ValueError('Too many or duplicate entries')
        if sum(i.file_size for i in infos)>MAX_BYTES: raise ValueError('Archive exceeds size limit')
        for i in infos:
            p=PurePosixPath(i.filename)
            if p.is_absolute() or '..' in p.parts or '\\' in i.filename or ':' in i.filename or i.is_dir() or stat.S_ISLNK(i.external_attr >> 16) or str(p)!=i.filename:
                raise ValueError('Unsafe archive entry: ' + i.filename)
            if i.filename!='release.json' and not i.filename.startswith(('site/','source/')): raise ValueError('Unexpected archive entry')
        meta=json.loads(z.read('release.json'))
        if meta.get('schema')!=1 or not isinstance(meta.get('files'),dict): raise ValueError('Invalid manifest')
        if set(names)!=(set(meta['files'])|{'release.json'}): raise ValueError('Manifest file list mismatch')
        for name,expected in meta['files'].items():
            data=z.read(name)
            if len(data)!=expected['bytes'] or digest(data)!=expected['sha256']: raise ValueError('Checksum mismatch: ' + name)
        for name in ['site/index.html','site/sw.js','source/build.py','source/scripts/prepare_pages.py']:
            if name not in meta['files']: raise ValueError('Missing required file: '+name)
        if digest(z.read('site/index.html'))!=meta['site_html_sha256']: raise ValueError('HTML version mismatch')
        return meta

def restore(archive, target, replace=False):
    archive=Path(archive).resolve(); target=Path(target).absolute()
    if target.is_symlink(): raise ValueError('Target cannot be a symlink')
    target=target.resolve()
    if target==ROOT or target in ROOT.parents or (ROOT in target.parents and target!=ROOT/'_site'):
        raise ValueError('Use _site or a separate external directory')
    if target==archive or target in archive.parents: raise ValueError('Archive cannot be inside restore target')
    meta=verify(archive)
    if target.exists() and (not target.is_dir() or not replace): raise ValueError('Existing directory requires --replace')
    target.parent.mkdir(parents=True,exist_ok=True)
    staging=Path(tempfile.mkdtemp(prefix='.restore-',dir=target.parent)); backup=None
    try:
        with zipfile.ZipFile(archive) as z:
            for name in meta['files']:
                if name.startswith('site/'):
                    p=staging/name[5:]; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(z.read(name))
        # Recheck extracted bytes before touching the destination.
        for name,entry in meta['files'].items():
            if name.startswith('site/') and digest((staging/name[5:]).read_bytes())!=entry['sha256']: raise ValueError('Restore checksum mismatch')
        if target.exists():
            backup=Path(tempfile.mkdtemp(prefix=target.name+'.previous-',dir=target.parent)); backup.rmdir(); target.rename(backup)
        try: staging.rename(target)
        except BaseException:
            if backup is not None: backup.rename(target)
            raise
    finally:
        if staging.exists(): shutil.rmtree(staging)
    return {'version':meta['version'],'restored_to':str(target),'previous_directory':str(backup) if backup else None,'production_modified':False}


def history(directory, output):
    """Verify every archive before writing anything; a catalog is not a deployment log."""
    directory, output = Path(directory).resolve(), Path(output).absolute()
    archives = sorted(directory.glob('*.zip'))
    if not directory.is_dir() or not archives:
        raise ValueError('No release ZIP archives found')
    entries, versions = [], set()
    for archive in archives:
        meta = verify(archive)
        if meta['version'] in versions:
            raise ValueError('Duplicate release version: ' + meta['version'])
        versions.add(meta['version'])
        entries.append({'version': meta['version'], 'archive': archive.name,
                        'site_html_sha256': meta['site_html_sha256'],
                        'archive_sha256': digest(archive.read_bytes())})
    result = {'schema': 1, 'scope': 'Verified local archives; not production deployment history',
              'ordering': 'archive filename ascending; not release chronology', 'releases': entries}
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix='.history-', dir=output.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2); f.write('\n')
        os.replace(temp, output)
    finally:
        if Path(temp).exists(): Path(temp).unlink()
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('create'); p.add_argument('--version',required=True); p.add_argument('--output',required=True)
    p=sub.add_parser('verify'); p.add_argument('archive')
    p=sub.add_parser('restore'); p.add_argument('archive'); p.add_argument('--target',required=True); p.add_argument('--replace',action='store_true')
    p=sub.add_parser('history'); p.add_argument('--directory',required=True); p.add_argument('--output',required=True)
    args=parser.parse_args()
    try:
        result=history(args.directory,args.output) if args.command=='history' else create(ROOT,args.output,args.version) if args.command=='create' else verify(args.archive) if args.command=='verify' else restore(args.archive,args.target,args.replace)
        print(json.dumps({k:v for k,v in result.items() if k!='files'},ensure_ascii=False,indent=2))
    except (ValueError, KeyError, OSError, zipfile.BadZipFile, json.JSONDecodeError) as e: parser.exit(1,'Release error: '+str(e)+'\n')
if __name__=='__main__': main()
