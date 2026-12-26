"""Freeze a release-addressed interactive edition; legacy URLs stay available.
Run as part of edition_routes.py, after all generated book/index inputs exist.
A new byte in any edition asset, shell markup, or worker policy changes the path.
"""
from pathlib import Path
import hashlib, json, re, shutil

TEXT = {'.js', '.mjs', '.css', '.webmanifest'}
PREFIX = re.compile(r'/edition-release/[0-9a-f]{24}/')
BOOT = re.compile(r'<script data-napkin-release>.*?</script>', re.S)
MARKER = '/*__NAPKIN_RELEASE_CONFIG__*/'
# The final pipeline manifest contains output hashes including this namespace;
# it is a stable provenance document, not an executable or release input.
PROVENANCE = 'data/pipeline-manifest.json'

def canonical_html(html):
    return PREFIX.sub('/edition/', BOOT.sub('', html))

def freeze(site: Path):
    source = site / 'edition'
    worker = Path(__file__).with_name('edition_worker.js').read_text(encoding='utf8')
    index = site / 'index.html'
    html = canonical_html(index.read_text(encoding='utf8'))
    files = sorted((f for f in source.rglob('*') if f.is_file() and f.relative_to(source).as_posix()!=PROVENANCE), key=lambda p: p.relative_to(source).as_posix())
    assert files and MARKER in worker
    h = hashlib.sha256()
    for name, data in [('shell',html.encode()), ('worker',worker.encode()), ('generator',Path(__file__).read_text(encoding='utf8').encode())]+[(f.relative_to(source).as_posix(),f.read_bytes()) for f in files]:
        h.update(name.encode()+b'\0'+hashlib.sha256(data).digest())
    version = h.hexdigest()[:24]
    prefix = '/edition-release/'+version+'/'
    base = site / 'edition-release'
    release = base / version
    release.mkdir(parents=True,exist_ok=True)
    existing = {f.relative_to(release).as_posix() for f in release.rglob('*') if f.is_file()}
    expected = {f.relative_to(source).as_posix() for f in files}
    if existing-expected:
        raise RuntimeError('Unexpected files under immutable edition namespace')
    for f in files:
        name = f.relative_to(source); dst = release/name
        data = f.read_bytes()
        if f.suffix in TEXT:
            data = data.replace(b'/edition/',prefix.encode())
            data = data.replace((prefix+PROVENANCE).encode(),('/edition/'+PROVENANCE).encode())
        dst.parent.mkdir(parents=True,exist_ok=True)
        if dst.exists():
            if dst.read_bytes()!=data:
                raise RuntimeError('Immutable edition namespace collision: '+str(name))
        else:
            dst.write_bytes(data)
    # All executable and stylesheet files are primed together, including all lazy
    # Lab modules and their helpers; no version alias/ignoreSearch can mix them.
    # Keep bulk book data on demand (offline-pack migration handles saved chapters).
    extras = {'atlas/graph.json','data/sources.json','data/embedded-pdf-figures.json',
              'data/search.json','data/problems.json','data/glossary.json',
              'reader-source/vocabulary.json','reader-source/prototype-boundaries.json',
              'manifest.webmanifest','icon.svg'}
    core = sorted(n for n in expected if Path(n).suffix in {'.js','.mjs','.css'} or n.startswith('fonts/') or n in extras)
    cfg = dict(release=version,prefix=prefix,assets=sorted(expected),core=core)
    sw = worker.replace(MARKER, 'const BUILD='+json.dumps(cfg,separators=(',',':'))+';')
    worker_name='sw-'+version+'.js'
    (site/worker_name).write_text(sw,encoding='utf8',newline='\n')
    (site/'sw.js').write_text(sw,encoding='utf8',newline='\n')  # update legacy registration too
    bootstrap = '<script data-napkin-release>if("serviceWorker"in navigator&&isSecureContext)navigator.serviceWorker.register("/'+worker_name+'",{scope:"/",updateViaCache:"none"}).catch(()=>{})</script>'
    index.write_text(html.replace('/edition/',prefix).replace('</head>',bootstrap+'</head>',1),encoding='utf8',newline='\n')
    # The build serves the newest namespace. Installed old workers keep their
    # exact immutable resources in their own CacheStorage until the next visit.
    for old in base.iterdir():
        if old.is_dir() and old!=release and re.fullmatch('[0-9a-f]{24}',old.name):
            shutil.rmtree(old)
    for old in site.glob('sw-*.js'):
        if old.name!=worker_name and re.fullmatch('sw-[0-9a-f]{24}[.]js',old.name):
            old.unlink()
    print('Frozen edition release:',version,len(expected),'assets;',len(core),'core')
    return version
