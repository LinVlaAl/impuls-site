"""Prepare an allowlisted GitHub Pages artifact after build.py; never upload checkout."""
from pathlib import Path
import argparse
import hashlib
import re
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
STATIC = {'manifest.json', 'manifest.webmanifest', 'robots.txt', 'sitemap.xml', 'CNAME', '.nojekyll'}

def prepare(root, output):
    root, output = Path(root).resolve(), Path(output).absolute()
    if output.is_symlink():
        raise ValueError('Output must not be a symlink')
    output = output.resolve()
    if output == root or output in root.parents or (root in output.parents and output != root / '_site'):
        raise ValueError('Output must be _site or a separate external directory')
    for name in ('index.html', 'sw.js'):
        p = root / name
        if p.is_symlink() or not p.is_file():
            raise ValueError('Missing regular bundle file: ' + name)
    html = (root / 'index.html').read_bytes()
    version = hashlib.sha256(html).hexdigest()[:24]
    sw = (root / 'sw.js').read_text(encoding='utf-8')
    if not re.search(r"const CACHE = PREFIX \+ 'shell-" + version + r"';", sw):
        raise ValueError('Stale bundle: run python build.py before packaging')
    files = [root / 'index.html', root / 'sw.js']
    for p in root.iterdir():
        if p.name in STATIC or re.fullmatch(r'icon-[A-Za-z0-9_-]+\.(png|svg|ico)', p.name):
            if p.is_symlink() or not p.is_file():
                raise ValueError('Static asset must be a regular file: ' + p.name)
            files.append(p)
    brochures = root / 'brochures'
    if brochures.is_symlink():
        raise ValueError('Symlinked brochures directory is forbidden')
    if brochures.exists():
        for p in brochures.rglob('*'):
            if p.is_symlink():
                raise ValueError('Symlinked brochure entry is forbidden')
            if p.is_file() and p.suffix.lower() == '.pdf':
                if not p.read_bytes().startswith(b'%PDF-'):
                    raise ValueError('Invalid PDF: ' + p.name)
                files.append(p)
    if (root / 'content_pipeline.py').is_file():
        import importlib.util
        spec = importlib.util.spec_from_file_location('packaging_content', root / 'content_pipeline.py')
        content = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(content)
        registry = content.document_registry(root)
        extra = [f['path'] for m in registry['models'] for f in m['files'] if f['path'].startswith('downloads/')]
        extra += [f['path'] for f in registry['common'] if f['available']]
        files.extend(root / path for path in extra)
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix='.pages-', dir=output.parent))
    try:
        for src in files:
            dst = staging / src.relative_to(root)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        (staging / '.nojekyll').touch()
        if output.exists():
            if not output.is_dir():
                raise ValueError('Output must be a directory')
            shutil.rmtree(output)
        staging.rename(output)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    return sorted(str(p.relative_to(output)) for p in output.rglob('*') if p.is_file())

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', default=str(ROOT / '_site'))
    args = parser.parse_args()
    files = prepare(ROOT, args.output)
    print('Pages artifact:', args.output)
    print('\n'.join(files))

if __name__ == '__main__':
    main()
