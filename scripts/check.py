"""Verify a complete edition's declared exact page partition and distributed files."""
import json, pathlib, hashlib
root=pathlib.Path(__file__).resolve().parents[1]/'site'
d=json.loads((root/'catalog.json').read_text(encoding='utf-8'));ns=set();all_pages=[]
for c in d['chapters']:
    b=(root/c['file']).read_bytes();assert b.startswith(b'%PDF') and b.rstrip().endswith(b'%%EOF')
    assert hashlib.sha256(b).hexdigest()==c['sha256'] and len(b)==c['size']
    assert all(1<=s['page']<=c['pages'] for s in c['sections'])
    assert c['n'] not in ns and c['pages']==c['end']-c['start']+1==len(c['pageLabels'])
    ns.add(c['n']);all_pages.extend(range(c['start'],c['end']+1))
assert all_pages==list(range(1,d['physicalPages']+1)), "Physical-page coverage has a gap or overlap"
assert set(k for p in d['parts'] for k in p['chapters'])==ns
assert [c['n'] for c in d['chapters'] if c['kind']=='chapter']==list(range(d['numberedChapters']))
assert hashlib.sha256((root/d['sourcePdf']).read_bytes()).hexdigest()==d['sourceHash']
assert len([p for p in d['parts'] if p['n']])==len(d['parts'])-1
print(f"{d['edition']}: {d['numberedChapters']} numbered chapters, {len(d['parts'])-1} numbered parts, {len(ns)} modules, {d['physicalPages']} physical pages, {sum(len(c['sections']) for c in d['chapters'])} outline destinations verified.")
