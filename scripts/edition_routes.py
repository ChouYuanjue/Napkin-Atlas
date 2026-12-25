"""Create portable, server-agnostic directory indexes for all canonical deep links."""
from pathlib import Path
import json,re,unicodedata
root=Path(__file__).resolve().parents[1]/'site'
cat=json.loads((root/'catalog.json').read_text(encoding='utf8'))
sha=lambda x: re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',x).encode('ascii','ignore').decode().lower()).strip('-')
slugs=[('ch-00-sales-pitches' if c['n']==0 else 'ch-'+str(c['n']).zfill(2)+'-'+sha(c['title']) if 0<c['n']<95 else 'app-d-notation' if 'notation' in c['title'].lower() else sha(c['title'])) for c in cat['chapters']]
labs=['dihedral-cayley','metric-balls','quotient-normal','linear-map-2d','discrete-fourier','orbit-stabilizer','quantum-circuit','epsilon-delta','complex-contour','covering-helix','commutative-chaser','spec-explorer']
paths=['labs','problems','glossary','about','review','sources','canvas','panorama']+['read/'+s for s in slugs]+['labs/'+s for s in labs]
shell=(root/'index.html').read_bytes()
for p in paths:
 d=root/p;d.mkdir(parents=True,exist_ok=True);(d/'index.html').write_bytes(shell)
print('Canonical directory index count',len(paths))
