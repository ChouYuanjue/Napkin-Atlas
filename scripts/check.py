"""Release integrity checks (run: python scripts/check.py)."""
import json, pathlib, hashlib
root=pathlib.Path(__file__).resolve().parents[1]/'site'
d=json.loads((root/'catalog.json').read_text(encoding='utf-8')); ns=set()
for c in d['chapters']:
    b=(root/c['file']).read_bytes();assert b.startswith(b'%PDF') and b.rstrip().endswith(b'%%EOF')
    assert hashlib.sha256(b).hexdigest()==c['sha256'] and len(b)==c['size']
    assert all(1<=s['page']<=c['pages'] for s in c['sections'])
    assert c['n'] not in ns;ns.add(c['n'])
assert set(k for p in d['parts'] for k in p['chapters'])==ns
print(f"{len(ns)} chapters; {len(d['parts'])} parts; {sum(c['pages'] for c in d['chapters'])} pages; {sum(len(c['sections']) for c in d['chapters'])} section destinations verified.")
