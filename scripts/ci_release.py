"""Prepare one immutable candidate bundle; never deploy or modify the source history."""
from pathlib import Path
import argparse, json, os, re, shutil, tempfile, zipfile
from release import create, verify, history, restore, digest
ROOT = Path(__file__).resolve().parents[1]

def prepare(root, output, previous=None, commit=None):
    root, output = Path(root).resolve(), Path(output).absolute()
    if output.is_symlink() or output.exists():
        raise ValueError('Output already exists or is a symlink; use a new directory')
    if output == root or output in root.parents or (root in output.parents and (root / 'artifacts') not in output.parents):
        raise ValueError('Output must be outside source or under artifacts/')
    # Reject symlinked parents before resolve or mkdir.
    if any(p.is_symlink() for p in output.parents):
        raise ValueError('Symlinked output parent forbidden')
    if commit is not None and not re.fullmatch(r'[0-9a-f]{40}', commit):
        raise ValueError('Commit must be a lowercase 40-character Git identifier')
    info = json.loads((root / 'release-info.json').read_text(encoding='utf-8'))
    version = info['version']
    if not isinstance(version, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,79}', version):
        raise ValueError('Invalid release version')
    older = []
    if previous is not None:
        previous = Path(previous).absolute()
        if previous.is_symlink() or not previous.is_dir():
            raise ValueError('Previous archives must be a regular directory')
        versions = {version}
        for p in sorted(previous.glob('*.zip')):
            if p.is_symlink() or not p.is_file():
                raise ValueError('Previous archive must be a regular file')
            meta = verify(p)
            if meta['version'] in versions:
                raise ValueError('Duplicate release version: ' + meta['version'])
            versions.add(meta['version']); older.append(p)
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix='.ci-release-', dir=output.parent))
    try:
        archives = staging / 'archives'; archives.mkdir()
        archive = archives / ('impuls-' + version + '.zip')
        for p in older:
            if p.name == archive.name:
                raise ValueError('Archive filename collision')
            shutil.copyfile(p, archives / p.name)
        create(root, archive, version)
        meta = verify(archive)
        catalog = history(archives, staging / 'release-history.json')
        # The recovery tool intentionally forbids arbitrary restore paths inside source.
        # Restore in an external temporary directory, then copy verified public files.
        with tempfile.TemporaryDirectory(prefix='impuls-ci-restore-') as recovery:
            restored = Path(recovery) / 'site'
            restore(archive, restored)
            shutil.copytree(restored, staging / 'site')
        public = {p.relative_to(staging / 'site').as_posix(): digest(p.read_bytes())
                  for p in (staging / 'site').rglob('*') if p.is_file()}
        expected = {name[5:]: item['sha256'] for name,item in meta['files'].items() if name.startswith('site/')}
        if public != expected:
            raise ValueError('Restored publication directory differs from archive')
        receipt = {'schema': 1, 'version': version, 'channel': info['channel'],
            'source_commit': commit, 'site_html_sha256': meta['site_html_sha256'],
            'current_archive': 'archives/' + archive.name,
            'current_archive_sha256': digest(archive.read_bytes()),
            'public_file_count': len(public), 'catalog_entries': len(catalog['releases']),
            'status': 'prepared-not-deployed',
            'notice': 'Checksums are integrity checks, not signatures. Commit is a supplied label, not a clean-tree attestation. Catalog covers only supplied archives, not deployments.'}
        (staging / 'candidate.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        staging.rename(output)
        return receipt
    finally:
        if staging.exists(): shutil.rmtree(staging)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', required=True)
    p.add_argument('--previous', help='Optional directory of verified older release ZIPs')
    p.add_argument('--commit')
    args = p.parse_args()
    try:
        print(json.dumps(prepare(ROOT, args.output, args.previous, args.commit), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, OSError, zipfile.BadZipFile) as exc:
        p.exit(1, 'Candidate error: '+str(exc)+'\n')
if __name__ == '__main__': main()
