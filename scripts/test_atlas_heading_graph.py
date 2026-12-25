"""Source-only Atlas heading gate, sharing the actual compiler extraction."""
import argparse,json,re
from pathlib import Path
from build_atlas_graph import source_heading_rows
from catalog_section_titles import semantic_titles,SECTION_PREFIX
p=argparse.ArgumentParser();p.add_argument('--site',type=Path,default=Path(__file__).resolve().parents[1]/'site');p.add_argument('--audit',type=Path);a=p.parse_args()
g=json.loads((a.site/'edition/atlas/graph.json').read_text(encoding='utf8'));c=json.loads((a.site/'catalog.json').read_text(encoding='utf8'));by_n={x['n']:x for x in c['chapters']}
raw=re.compile(r'\\[A-Za-z]+');checked=0;catalog_matches=0;no_pdf_addr=0
for n in range(95):
 f=a.site/'semantic'/f'ch-{n}.fragment.html';expected=source_heading_rows(f);actual=g['chapters'][str(n)]['s']
 assert actual==expected,(n,actual,expected)
 titles=semantic_titles(f);sections=by_n[n]['sections']
 if len(sections)==len(titles) and titles:
  assert [x['title'] for x in sections]==titles,(n,sections,titles);catalog_matches+=1
 elif not sections:no_pdf_addr+=1
 checked+=len(actual)
 for k,t in actual:assert k and not raw.search(t),(n,k,t)
display=[x[k] for x in g['nodes'] for k in ('label','short','pitch','motif')]+[t for ch in g['chapters'].values() for t in ch['m'].values()]
assert not any(raw.search(x) for x in display)
motif=next(x['motif'] for x in g['nodes'] if x['id']=='measure-pr');assert motif=='Lebesgue integral · measure space',motif
ch15=g['chapters']['15']['s'][1];assert ch15[1].startswith('§15.2 ') and 'V ≅ V∨' in ch15[1],ch15
result={'numberedModules':95,'sourceAnchoredHeadings':checked,'catalogSameCountModulesMatched':catalog_matches,'modulesWithoutPdfRows':no_pdf_addr,'rawLatexDisplayMatches':0,'measureMotif':motif,'chapter15Section2':ch15}
print(json.dumps(result,ensure_ascii=False))
if a.audit:a.audit.parent.mkdir(exist_ok=True,parents=True);a.audit.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
