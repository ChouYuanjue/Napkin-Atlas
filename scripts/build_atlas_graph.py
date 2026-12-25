"""Compile the canonical course chart directly from Evan Chen's digraph.tex."""
from pathlib import Path
from html.parser import HTMLParser
import argparse, json, re
from html import unescape
from catalog_section_titles import semantic_titles, SECTION_PREFIX

class SourceBlocks(HTMLParser):
    def __init__(self):
        super().__init__(); self.sections=[]; self.h=None; self.ref=None; self.samples=[]; self.chili=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='h2': self.h=[a.get('id',''),'']
        if tag in ('section','aside','div','article') and a.get('id') and a['id'].split(':')[0] in ('thm','def','lem','pr'):
            if len(self.samples)<3: self.samples.append(a['id'])
    def handle_data(self,d):
        if self.h is not None: self.h[1]+=d
    def handle_endtag(self,tag):
        if tag=='h2' and self.h: self.sections.append(self.h);self.h=None

def source_heading_rows(fragment):
    # Catalog and Blueprint deliberately share one authoritative plain-MathML
    # extraction. Keep the live source anchor and its original numbered § prefix;
    # do not infer or change physical PDF section addresses.
    doc=SourceBlocks();doc.feed(fragment.read_text(encoding='utf-8-sig'))
    titles=semantic_titles(fragment)
    if len(doc.sections)!=len(titles):
        raise ValueError(f'Source H2 address/title count mismatch in {fragment.name}')
    return [[anchor,(SECTION_PREFIX.match(raw).group(0).strip()+' ' if SECTION_PREFIX.match(raw) else '')+title]
            for (anchor,raw),title in zip(doc.sections,titles) if anchor]

def build(src,site):
    read=lambda f:f.read_text(encoding='utf-8-sig')
    graph=read(src/'tex/frontmatter/digraph.tex')
    sales=read(src/'tex/frontmatter/salespitch.tex')
    anchors=json.loads(read(site/'semantic/anchor-index.json'))
    reports={x['n']:x for x in json.loads(read(site/'semantic/report.json'))['chapters']}
    cat=json.loads(read(site/'catalog.json')); byn={x['n']:x for x in cat['chapters']}
    pitches={a:b for a,b in re.findall(r'\\pitch\{([^}]+)\}([\s\S]*?)(?=\\pitch\{|\\end\{itemize\}|\Z)',sales)}
    from html import unescape
    html=read(site/'semantic/ch-0.fragment.html')
    blocks=re.findall(r'<li><p><span class="sans-serif"><strong>\.</strong></span><br\s*/?>\s*([\s\S]*?)</p>',html)
    keys=re.findall(r'\\pitch\{(part:[^}]+)\}',sales)
    clean=lambda x:' '.join(unescape(re.sub(r'<[^>]+>','',re.sub(r'<annotation\b[\s\S]*?</annotation>|<a class="footnote-ref"[\s\S]*?</a>','',x))).split())
    pitchtext=dict(zip(keys,map(clean,blocks))) if len(keys)==len(blocks) else {}
    nodes=[]; coords={}; edges=[]; omitted=[]; summaries={}
    alias={'Abs Alg':'Abstract Algebra','Topology':'Topology','Lin Alg':'Linear Algebra','Grp Act':'Group Actions','Grp Classif':'Group Classification','Rep Th':'Representation Theory','Quantum':'Quantum Theory','Calc':'Calculus','Cmplx Ana':'Complex Analysis','Measure/Pr':'Measure & Probability','Diff Geo':'Differential Geometry','Alg NT 1':'Algebraic Number Theory I','Alg NT 2':'Algebraic Number Theory II','Alg Top 1':'Algebraic Topology I','Cat Th':'Category Theory','Alg Top 2':'Algebraic Topology II','Alg Geo 1':'Algebraic Geometry I','Alg Geo 2-3':'Affine Schemes','Set Theory':'Set Theory'}
    for line in graph.splitlines():
        line=line.split('%',1)[0].strip()
        m=re.match(r'\\(reqhalfcourse|halfcourse)\s+(\d+),(\d+):\{Ch (.*?)\}\{\\hyperref\[([^]]+)\]\{([^}]+)\}',line)
        if m:
            typ,x,y,ex,key,short=m.groups(); ns=[]
            for segment in ex.split(','):
                vals=[anchors[v]['chapter'] for v in re.findall(r'\\ref\*?\{([^}]+)\}',segment)]
                ns.extend(range(vals[0],vals[-1]+1))
            ident=short.lower().replace(' ','-').replace('/','-')
            if key.startswith('part:'):pk=key
            else: pk='part:groups'
            motifs=[re.sub(r'\\[A-Za-z]+|\$|[{}]','',v).strip() for v in re.findall(r'\\buzzword\{([^{}]+)\}',pitches.get(pk,''))]
            if short=='Quantum': motifs=['states','measurements','circuits']
            motifs=list(dict.fromkeys(v for v in motifs if v))
            coords[(int(x),int(y))]=ident
            nodes.append(dict(id=ident,label=alias[short],short=short,pitch=pitchtext.get(pk,'')[:850],entry=typ=='reqhalfcourse',x=int(x),y=int(y),chapters=list(dict.fromkeys(ns)),motif=' · '.join(motifs[:3]) or byn[ns[0]]['title'],part=key))
        n=re.match(r'\\(prereqc|coreqc)\s+(\d+),(\d+),(\d+),(\d+);(-?\d+):',line)
        if n:
            kind,*a=n.groups(); x,y,u,v,b=map(int,a); edge=[coords[(x,y)],coords[(u,v)],'required' if kind=='prereqc' else 'optional',b]
            if edge not in edges: edges.append(edge)
    for n in range(95):
        fragment=site/f'semantic/ch-{n}.fragment.html'; headings=source_heading_rows(fragment)
        marks=[x for x,v in anchors.items() if v.get('chapter')==n and x.split(':')[0] in ('def','thm','lemma','lem')][:3]
        ch=reports.get(n,{}); samples={k:anchors[k].get('title') or k for k in marks}
        chp=src/ch.get('source',''); tx=read(chp) if chp.is_file() else ''
        chili=max((i for s,i in [('one',1),('two',2),('three',3)] if '\\'+s+'chili' in tx),default=0)
        summaries[n]={'s':headings,'m':samples,'mins':max(1,round(ch.get('htmlWords',1200)/170)),'chili':chili}
    assert len(nodes)==19 and len(edges)>30
    display=[x[k] for x in nodes for k in ('label','short','pitch','motif')]
    display += [title for c in summaries.values() for _,title in c['s']]
    display += [title for c in summaries.values() for title in c['m'].values()]
    leaking=[text for text in display if re.search(r'\\[A-Za-z]+',text)]
    assert not leaking, f'Raw LaTeX in Atlas display strings: {leaking[:4]}'

    p=site/'edition/atlas';p.mkdir(exist_ok=True,parents=True);(p/'graph.json').write_text(json.dumps({'nodes':nodes,'edges':edges,'chapters':summaries},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    print(len(nodes),'domains,',len(edges),'distinct source edges,',len(summaries),'chapter summaries')
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('upstream',type=Path); parser.add_argument('--site',type=Path,default=Path(__file__).resolve().parents[1]/'site');args=parser.parse_args();build(args.upstream,args.site)
