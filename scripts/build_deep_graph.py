"""Deterministic, source-backed connected-edition graph. No Internet or inferred citations."""
from pathlib import Path
from lxml import html,etree
from collections import Counter,defaultdict
from urllib.parse import unquote,urlsplit,parse_qs
import argparse, copy, hashlib, json, re, unicodedata, gzip
ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'site'
OUT=SITE/'edition/data'
AUX={'proof','subproof','hint','sol'}
VOCAB_KINDS={'definition','theorem','lemma','proposition','corollary','problem','sproblem','dproblem'}
def read(p):return p.read_text(encoding='utf-8')
def load(p):return json.loads(read(p))
def dump(name,data):
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'),sort_keys=True)+'\n',encoding='utf-8')
def txt(x):return ' '.join(' '.join(x.xpath('.//text()[not(ancestor::annotation)]')).split())
def trim(t,n=90):return ' '.join(t.split())[:n]
def kind(x):
    c=x.get('class','').split()
    return next((z for z in c if z!='statement'),'') if 'statement' in c else ''
def slug(c):
    t=re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',c['title']).encode('ascii','ignore').decode().lower()).strip('-')
    if c['n']==0:return 'ch-00-sales-pitches'
    if 0<c['n']<100:return f"ch-{c['n']:02d}-{t}"
    return 'app-d-notation' if 'notation' in c['title'].lower() else t
def safe_url(u):
    try:
        v=urlsplit(u)
        return bool(v.scheme in ('https','http') and v.netloc and not v.username and not v.password)
    except ValueError:return False
def statement_name(kind, source):
    # Only the outer environment owns the title. Nested lists may have
    # unrelated options such as [(a)]. Respect TeX groups and inner brackets.
    match=re.match(r'\s*\\begin\{'+re.escape(kind)+r'\}\s*\[',source)
    if not match:return None
    start=match.end()
    braces=0
    depth=1
    for token in re.finditer(r'\\.|[{}\[\]]',source[start:]):
        char=token[0]
        if char=='{':braces+=1
        elif char=='}':braces-=1
        elif not braces and char=='[':depth+=1
        elif not braces and char==']':
            depth-=1
            if not depth:
                name=source[start:start+token.start()].strip()
                if not re.match(r'[a-zA-Z]+\s*=',name):
                    return plain_tex(name)
                return None
    return None

def plain_tex(s):
    s=s.replace(r'\"{a}','ä').replace(r'{\"a}','ä').replace(r'\"{o}','ö').replace(r'{\"o}','ö').replace(r'\"{u}','ü').replace(r'{\"u}','ü').replace(r'\&','&').replace('~',' ')
    return ' '.join(s.replace('{','').replace('}','').split())
ALLOWED=set('p div span strong em b i u s small sub sup br ul ol li dl dt dd blockquote table tbody thead tr th td code kbd math semantics annotation mrow mi mn mo mtext ms mspace msup msub msubsup munder mover munderover mfrac msqrt mroot mfenced mtable mtr mtd mstyle menclose mphantom mpadded maction mmultiscripts mprescripts none merror mlabeledtr'.split())
MATH_ATTR=set('xmlns display mathvariant mathsize mathcolor mathbackground stretchy fence separator form lspace rspace accent accentunder largeop movablelimits minsize maxsize width height depth voffset linethickness numalign denomalign open close separators notation columnalign rowalign columnspacing rowspacing columnlines rowlines columnspan rowspan scriptlevel displaystyle encoding'.split())
def append_text(dest,t):
    if not t:return
    if len(dest):dest[-1].tail=(dest[-1].tail or '')+t
    else:dest.text=(dest.text or '')+t
def clean_tree(x, math=False):
    tag=str(x.tag).lower()
    if tag in ('script','style','iframe','object','embed','img','svg','noscript','details','summary') or kind(x) in AUX or x.get('class')=='statement-heading':return None
    math=math or tag=='math'
    # Flatten links but retain their visible mathematical labels.
    if tag=='a':tag='span'
    y=etree.Element(tag if tag in ALLOWED else 'span')
    if math:
        for k,v in x.attrib.items():
            if k in MATH_ATTR:y.set(k,v)
    y.text=x.text
    for child in x:
        if isinstance(child.tag,str):
            z=clean_tree(child,math)
            if z is not None:y.append(z)
        append_text(y,child.tail)
    return y
def shrink_node(x,budget):
    """Recursively keep whole MathML subtrees; limit visible text, not TeX annotation bytes."""
    if budget<=0:return None,0,True
    if x.tag=='math':
        n=len(txt(x));y=copy.deepcopy(x);y.tail=None;return y,n,n>budget
    y=etree.Element(x.tag); used=0;trunc=False
    for k,v in x.attrib.items():y.set(k,v)
    if x.text:
        t=x.text[:budget];y.text=t;used+=len(t)
        if len(t)<len(x.text):return y,used,True
    for a in x:
        if used>=budget:trunc=True;break
        b,n,c=shrink_node(a,budget-used)
        if b is not None:y.append(b);used+=n
        if c:trunc=True;break
        if a.tail:
            t=a.tail[:budget-used];append_text(y,t);used+=len(t)
            if len(t)<len(a.tail):trunc=True;break
    return y,used,trunc
def snippet(el,limit=450):
    wrapper=etree.Element('div')
    if el.text and el.text.strip():append_text(wrapper,el.text)
    for child in el:
        if not isinstance(child.tag,str):continue
        if child.get('class')=='statement-heading' or child.tag in ('summary','strong') and child.get('class','').startswith('statement-heading'):continue
        z=clean_tree(child)
        if z is not None:wrapper.append(z)
        append_text(wrapper,child.tail)
    out,_,more=shrink_node(wrapper,limit)
    if more:append_text(out,'…')
    return etree.tostring(out,encoding='unicode',method='xml')
def sanitized_html(el):
    z=clean_tree(el)
    return etree.tostring(z,encoding='unicode',method='xml') if z is not None else ''
def paragraph(a):
    return next((x for x in [a,*a.iterancestors()] if x.tag in ('p','li','figure','figcaption','td')),a.getparent())
def parse_bib(path):
    raw=read(path)
    data=[]
    entries=list(re.finditer(r'^@(\w+)\s*\{\s*([^,\n]+),',raw,re.M))
    for i,m in enumerate(entries):
        chunk=raw[m.end():entries[i+1].start() if i+1<len(entries) else len(raw)]
        fields=list(re.finditer(r'^\s*([A-Za-z]\w*)\s*=\s*',chunk,re.M))
        d={}
        for j,f in enumerate(fields):
            value=chunk[f.end():fields[j+1].start() if j+1<len(fields) else len(chunk)].strip()
            # all authored values are quoted strings; ignore subsequent // comments.
            q=re.match(r'"((?:\\.|[^"\\])*)"\s*,?',value,re.S)
            if q:value=q[1]
            else:
                q=re.match(r'\{(.*?)\}\s*,',value,re.S)
                if q:value=q[1]
                else:value=value.splitlines()[0].rstrip(',').strip('"')
            field=f[1].lower()
            # URL is a literal address, not LaTeX prose. Preserve every authored
            # byte inside its BibTeX delimiters, especially Unix-home '~'.
            d[field]=value if field=='url' else plain_tex(value)
        data.append((m[1],m[2].strip(),d))
    return data
def raw_bib_url_bytes(path):
    """Independent literal URL extraction from the original BibTeX bytes."""
    raw=path.read_bytes()
    entries=list(re.finditer(rb'^@\w+\s*\{\s*([^,\r\n]+),',raw,re.M))
    result={}
    for i,entry in enumerate(entries):
        key=entry[1].strip().decode('utf-8')
        block=raw[entry.end():entries[i+1].start() if i+1<len(entries) else len(raw)]
        fields=list(re.finditer(rb'^[ \t]*url[ \t]*=\s*',block,re.M|re.I))
        if not fields:continue
        if len(fields)!=1 or key in result:raise RuntimeError('Duplicate original BibTeX URL: '+key)
        value=block[fields[0].end():]
        literal=re.match(rb'"((?:\\.|[^"\\])*)"\s*,?',value,re.S)
        if literal is None:literal=re.match(rb'\{([^{}]*)\}\s*,?',value,re.S)
        if literal is None:raise RuntimeError('Unsupported nonliteral BibTeX URL: '+key)
        result[key]=literal[1]
    return result

def source_url_fidelity(upstream,sources):
    """Fail closed if any source URL diverges from literal author bytes or contains whitespace."""
    counts={};author_tildes=[];bib_sha={}
    for field,bib in [('authorReferences','references.bib'),('imageAttributions','images.bib')]:
        path=upstream/bib
        expected=raw_bib_url_bytes(path)
        rows=sources[field]
        actual={row['id']:row['url'].encode('utf-8') for row in rows if 'url' in row}
        if len(actual)!=sum('url' in row for row in rows) or actual!=expected:
            keys=sorted(k for k in set(expected)|set(actual) if expected.get(k)!=actual.get(k))
            raise RuntimeError('Literal URL fidelity failed for '+bib+': '+', '.join(keys))
        counts[field]=len(expected)
        bib_sha[bib]=hashlib.sha256(path.read_bytes()).hexdigest()
        if field=='authorReferences':author_tildes=sorted(k for k,u in expected.items() if b'~' in u)
    url_count=0;bad=[]
    def walk(value,path=''):
        nonlocal url_count
        if isinstance(value,list):
            for i,item in enumerate(value):walk(item,f'{path}[{i}]')
        elif isinstance(value,dict):
            for key,item in value.items():
                if isinstance(item,str) and key.lower().endswith('url'):
                    url_count+=1
                    if any(c.isspace() for c in item):bad.append((path,key,item))
                else:walk(item,path+'.'+key)
    walk(sources,'sources')
    if bad:raise RuntimeError('Whitespace in generated source URL field(s): '+str(bad))
    return dict(exactReferencesBibUrls=True,exactImagesBibUrls=True,authorReferenceUrlCount=counts['authorReferences'],imageAttributionUrlCount=counts['imageAttributions'],authorTildeUrlIds=author_tildes,totalUrlFields=url_count,whitespaceUrlFields=0,bibFileSha256=bib_sha)

def access(d,t):
    u=d.get('url',''); note=d.get('note','')
    if 'dead link' in note.lower():return 'dead_in_source'
    if 'web.archive.org' in u:return 'archived_url'
    if 'arxiv.org' in u or '.pdf' in u.lower():return 'free_online_pdf'
    if t.lower()=='book' or d.get('doi') or not u:return 'book_or_doi'
    return 'blog_or_web'
def add_source(typ,key,d,provenance='explicit_source'):
    s=dict(id=key,title=d.get('title') or key,authors=d.get('author',''),accessKind=access(d,typ),provenance=provenance,citedByDomains=[],citedByChapters=[],citedByStatements=[])
    if key.startswith(('ref:','img:')):s['bibKey']='['+key+']'
    if key in ('ref:55a','ref:55b','ref:145a','ref:18-435'):
        s['accessKind']='course_notes'
        s['editor']=d.get('editor','')
    for k,v in [('year',d.get('year')),('publisherOrInstitution',d.get('institution') or d.get('publisher')),('isbnOrDoi',d.get('doi') or d.get('isbn')),('url',d.get('url')),('licenseOrNote',d.get('note'))]:
        if v and (k!='url' or safe_url(v)):s[k]=v
    return s
def printed_bibliography_labels(bibliography,pdf,bbl=None):
    labels={};keys={s['id'] for s in bibliography}
    if bbl:
        data=read(bbl)
        for m in re.finditer(r'\\entry\{([^{}]+)\}.*?(?=\\endentry)',data,re.S):
            key=m[1]
            if key not in keys:continue
            block=m[0];lab=re.search(r'\\field\{labelalpha\}\{([^{}]+)\}',block)
            if not lab:raise RuntimeError('Compiled Biber entry missing alphabetic label '+key)
            extra=re.search(r'\\field\{extraalpha\}\{(\d+)\}',block);label=lab[1]
            if extra and int(extra[1])>0:
                n=int(extra[1]);suffix=''
                while n:n,a=divmod(n-1,26);suffix=chr(97+a)+suffix
                label+=suffix
            labels[key]='['+label+']'
        provenance='local_compiled_biber_bbl'
        source_sha=hashlib.sha256(bbl.read_bytes()).hexdigest()
    else:
        import fitz
        with fitz.open(pdf) as doc:printed='\n'.join(page.get_text() for page in doc)
        def matchnorm(s):return ''.join(c.lower() for c in unicodedata.normalize('NFKD',s or '') if c.isalnum())
        matches=list(re.finditer(r'(?m)^\[([A-Za-z][A-Za-z0-9]*)\]\s*$',printed))
        if not matches:raise RuntimeError('No printed bibliography labels found in the pinned PDF')
        for i,m in enumerate(matches):
            chunk=matchnorm(printed[m.end():matches[i+1].start() if i+1<len(matches) else len(printed)])
            candidates=[]
            for s in bibliography:
                title=matchnorm(s.get('title'));author=matchnorm((s.get('authors') or '').split(' and ')[0])
                if title and title in chunk and (not author or author in chunk):candidates.append(s['id'])
            if len(candidates)!=1:raise RuntimeError(f'Printed citation [{m[1]}] could not be matched uniquely to source bibliography: {candidates}')
            if candidates[0] in labels:raise RuntimeError('Duplicate printed label for bibliography key '+candidates[0])
            labels[candidates[0]]='['+m[1]+']'
        provenance='matching_pinned_pdf_printed_bibliography'
        source_sha=hashlib.sha256(pdf.read_bytes()).hexdigest()
    if len(set(labels.values()))!=len(labels):raise RuntimeError('Printed citation labels are not unique')
    return {'labels':labels,'provenance':provenance,'sha256':source_sha}
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--upstream',type=Path,default=ROOT.parent/'NapkinSourceBrief/original-book');ap.add_argument('--bbl',type=Path);ap.add_argument('--bibliography-pdf',type=Path,default=SITE/'books/ch-391.pdf')
    args=ap.parse_args(); upstream=args.upstream
    catalog=load(SITE/'catalog.json'); chapters={c['n']:c for c in catalog['chapters']}; order={n:i for i,n in enumerate(chapters)}
    atlas=load(SITE/'edition/atlas/graph.json')
    domain={int(n):x['id'] for x in atlas['nodes'] for n in x['chapters']}
    anchor_index=load(SITE/'semantic/anchor-index.json')
    parts={v['part']:k for k,v in anchor_index.items() if 'part' in v and 'chapter' not in v}
    from lab_registry import read_labs
    lab_by_ch=defaultdict(list)
    for lab in read_labs(SITE):
        for n in lab['chapters']:lab_by_ch[int(n)].append(lab['id'])
    raw_voc=load(SITE/'edition/reader-source/vocabulary.json')
    source_labels=set()
    for f in sorted((upstream/'tex').rglob('*.tex')):
        source_labels.update(re.findall(r'\\label\{([^{}\n]+)\}',read(f)))
    docs={};raw={};by_elem={};owner={};sections={};scoped={};aliases={};ambiguous=set();all_nodes={};statements={};contexts={};positions={};labels=defaultdict(list)
    counts=Counter(); ref_counts=Counter(); external_raw=Counter()
    for n,c in chapters.items():
        docs[n]=html.fromstring('<article>'+read(SITE/'semantic'/f'ch-{n}.fragment.html')+'</article>')
        rp=SITE/'edition/reader-source'/f'ch-{n}.json'
        raw[n]=load(rp) if rp.exists() else {'source':'','blocks':{}}
    def alias(n,a,key):
        if not a:return
        scoped[n,a]=key
        aliases[slug(chapters[n])+'#'+a]=key
        if a in ambiguous:return
        before=aliases.get(a)
        if before is not None and before!=key:aliases.pop(a,None);ambiguous.add(a)
        else:aliases[a]=key
    def add(n,el,key,k,label,dom,sec,si,raw_block='',canonical=None):
        if key in all_nodes:key=slug(chapters[n])+'#'+key
        c=chapters[n]; title=label; m=re.search(r'(?:[A-Z]\.)?[0-9]+(?:\.[0-9]+)+|[0-9]+[A-Z]+',label)
        name=statement_name(k,raw_block)
        x=dict(id=key,domId=dom,anchorId=canonical or dom,chapterSlug=slug(c),chapterNumber=str(n),chapterTitle=c['title'],partId=parts.get(c['part'],f'part:{c["part"]}'),atlasNodeId=domain.get(n,''),sectionId=sec,kind=k,label=label,title=title,importance=('starred' if k=='sproblem' else 'daggered' if k=='dproblem' else 'normal'),chili=next((j for lex,j in [('threechili',3),('twochili',2),('onechili',1)] if '\\'+lex in raw_block),0),mathmlSnippetHtml=snippet(el) if el is not None else '',labIds=list(lab_by_ch[n]) if k not in AUX else [],definesVocab=[],inExplicit=[],outExplicit=[],inVocab=[],outVocab=[],externalEdgeIds=[])
        if m:x['number']=m[0]
        if name:x['name']=name
        if x["labIds"]:x["labAssociation"]="chapter"
        if k not in ('section','chapter','part','book'):statements[key]=x
        else:contexts[key]=x
        all_nodes[key]=x;positions[key]=(order[n],si)
        if dom:alias(n,dom,key)
        if canonical:alias(n,canonical,key)
        if el is not None:by_elem[el]=key
        return key
    for n,c in chapters.items():
        doc=docs[n]; typed=doc.xpath('.//*[contains(concat(" ",@class," ")," statement ")]')
        for el in typed:
            k=kind(el)
            if k:counts[k]+=1
            else:counts['untyped_wrappers']+=1
        head=next(iter(doc.xpath('.//h1[@id]')),None)
        hid=head.get('id') if head is not None else ''
        ckey=add(n,head,hid or f'ch-context-{n}','chapter',c['title'],hid,'',0,canonical=hid); sections[n,0]=ckey
        alias(n,'',ckey)
        sec=ckey;si=0
        for el in doc.iter():
            if el is head:owner[el]=ckey;continue
            if el.tag in ('h2','h3','h4') and el.get('id') and not any(kind(x) for x in el.iterancestors()):
                si+=1; hid=el.get('id');sec=add(n,el,hid,'section',txt(el),hid,hid,si,canonical=hid);sections[n,si]=sec
            k=kind(el)
            if k in AUX:
                dom=el.get('id')
                parent=next((by_elem[v] for v in el.iterancestors() if v in by_elem and kind(v)),None)
                evidence='nested_statement' if parent else ''
                if parent is None:
                    heading=trim(txt(el),175)
                    named=re.search(r'Proof of (Theorem|Lemma|Proposition|Corollary|Fact)\s+([0-9]+(?:\.[0-9]+)+)',heading,re.I)
                    if named:
                        target=named[1].title()+' '+named[2]
                        ids=labels.get((n,target),[])
                        if len(ids)==1:parent=ids[0];evidence='explicit_proof_heading'
                if parent is None:
                    prev=el.getprevious();between=0
                    while prev is not None and not kind(prev) and prev.tag not in ('h1','h2','h3','h4') and between<5:
                        prev=prev.getprevious();between+=1
                    while prev is not None and kind(prev) in AUX:prev=prev.getprevious()
                    if prev is not None and prev in by_elem and kind(prev) and kind(prev) not in AUX:
                        pk=kind(prev)
                        if between==0 or (k in ('proof','subproof') and pk in ('theorem','lemma','proposition','corollary','fact','claim')) or (k in ('hint','sol') and pk in ('problem','sproblem','dproblem','exercise','ques')):
                            parent=by_elem[prev];evidence='adjacent_statement' if between==0 else 'preceding_statement_with_intervening_prose'
                parent=parent or sec
                by_elem[el]=parent
                alias(n,dom,parent)
                all_nodes[parent].setdefault('attachedBlocks',[]).append(dict(domId=dom,kind=k,ownershipEvidence=evidence or 'section_prose_no_verified_statement_owner'))
            elif k:
                dom=el.get('id'); label=el.get('data-title') or k
                candidates=[]
                for a in el.xpath('.//*[@id]'):
                    label_id=a.get('id'); entry=anchor_index.get(label_id,{})
                    if label_id in source_labels and entry.get('chapter')==n and next((v for v in a.iterancestors() if kind(v)),None) is el:
                        candidates.append(label_id)
                can=candidates[0] if candidates else dom
                rb=raw[n]['blocks'].get(dom,'')
                if isinstance(rb,dict):rb=rb.get('tex','')
                key=add(n,el,can,k,label,dom,all_nodes[sec]['anchorId'],si,str(rb),canonical=can)
                for a in candidates:alias(n,a,key)
                labels[n,label].append(key)
            owner[el]=sec
        # Map all retained document anchors to the nearest exact typed statement or section;
        # scoped IDs preserve reused generic HTML anchors and footnotes.
        for el in doc.xpath('.//*[@id]'):
            aid=el.get('id')
            if (n,aid) in scoped:continue
            parent=next((by_elem[x] for x in [el,*el.iterancestors()] if x in by_elem),owner.get(el,ckey))
            alias(n,aid,parent)
        for p,l in parts.items():
            if c.get('part')==p and n==200+p:alias(n,l,ckey)
    # Attach embedded proof/hint/solution nodes to actual surrounding text only.
    def attached(el):return by_elem[el]
    def origin(n,a):
        st=next((x for x in a.iterancestors() if kind(x)),None)
        if st is None:return owner.get(a,sections[n,0]),'cites_in_prose'
        k=kind(st)
        if k in ('proof','subproof'):return attached(st),'cites_in_proof'
        if k in ('hint','sol'):return attached(st),'cites_in_hint_sol'
        return by_elem[st],'cites_in_statement'
    bibliography=[add_source(t,k,d) for t,k,d in parse_bib(upstream/'references.bib')]
    printed=printed_bibliography_labels(bibliography,args.bibliography_pdf,args.bbl)
    if not set(printed['labels']).issubset({s['id'] for s in bibliography}):raise RuntimeError('Printed labels do not match original bibliography')
    for s in bibliography:
        s['bibtexKey']=s['id']
        if s['id'] in printed['labels']:
            s['bibKey']=printed['labels'][s['id']];s['printedBibliographyLabel']=True
        else:s['printedBibliographyLabel']=False
    images=[add_source(t,k,d) for t,k,d in parse_bib(upstream/'images.bib')]
    community=[]
    readme=read(upstream/'README.md')
    for key,repo,label in [('community:lean4','proofs','Napkin formal proofs (Lean 4)'),('community:typst','solutions','Napkin human-readable solutions (Typst)')]:
        u='https://github.com/napkin-community/'+repo
        if u not in readme:raise RuntimeError('Missing README source '+u)
        s=add_source('community',key,dict(title=label,url=u),provenance='community_readme');s['accessKind']='community_repo'
        s['licenseOrNote']='Listed in the original book README; no individual theorem coverage asserted.'
        if repo=='solutions' and 'https://napkin-community.github.io/solutions/' in readme:s['additionalUrl']='https://napkin-community.github.io/solutions/'
        community.append(s)
    src={s['id']:s for s in bibliography+images+community}
    inline=[]
    edges=[]; duplicate=Counter(); edge_index={}; unres=[]; discarded=[]; raw_url_paths=defaultdict(set);url_seen=set();external_origins=defaultdict(set)
    source_paths={}
    for n,s in raw.items():
        f=s.get('source','')
        if f and (upstream/f).is_file():source_paths[n]=f
    for f in sorted((upstream/'tex').rglob('*.tex')):
        content=read(f)
        for u in re.findall(r'\\(?:url|href)\{([^{}\n]+)\}',content):
            u=u.replace(r'\%','%').replace(r'\_','_').replace(r'\&','&')
            if safe_url(u):raw_url_paths[u].add(f.relative_to(upstream).as_posix())
    def edge(fr,to,relation,prov,quote='',evidence=None,raw_chapter_link=False):
        if fr==to:
            discarded.append(dict(fromId=fr,toId=to,relation=relation,contextQuote=quote,rawChapterLink=raw_chapter_link));return
        a=all_nodes[fr];b=all_nodes.get(to)
        category='explicit_internal' if relation.startswith('cites_in_') else 'vocab' if relation=='uses_vocab_concept' else 'external'
        base=(fr,to,category,prov)
        duplicate[base]+=1
        if base in edge_index:
            e=edge_index[base];e['occurrences']+=1
            e['sourceOccurrenceCount']+=int(raw_chapter_link)
            if relation not in e['relations']:e['relations'].append(relation)
            if evidence:e['evidenceOccurrences'].append(dict(relation=relation,contextQuote=quote,**evidence))
            # Prefer the most specific attached proof or answer evidence as the primary display label.
            priority={'cites_in_prose':0,'cites_in_statement':1,'cites_in_hint_sol':2,'cites_in_proof':3}
            if priority.get(relation,0)>priority.get(e['relation'],0):
                e['relation']=relation
                if quote:e['contextQuote']=quote
            return
        ident='e-'+hashlib.sha256(('\0'.join(base)).encode('utf-8')).hexdigest()[:22]
        e=dict(id=ident,**{'from':fr,'to':to},relation=relation,relations=[relation],occurrences=1,sourceOccurrenceCount=int(raw_chapter_link),provenance=prov,crossChapter=bool(b and a['chapterSlug']!=b['chapterSlug']),crossDomain=bool(b and a['atlasNodeId'] and b['atlasNodeId'] and a['atlasNodeId']!=b['atlasNodeId']),evidenceOccurrences=[])
        if quote:e['contextQuote']=quote
        if evidence:e['evidence']=evidence;e['evidenceOccurrences'].append(dict(relation=relation,contextQuote=quote,**evidence))
        edges.append(e);edge_index[base]=e
        if relation.startswith('cites_in_'):
            a['outExplicit'].append(ident);b['inExplicit'].append(ident)
        elif relation=='uses_vocab_concept':
            a['outVocab'].append(ident);b['inVocab'].append(ident)
        else:
            a['externalEdgeIds'].append(ident);external_origins[to].add(fr)
            s=src[to]
            if a['atlasNodeId'] and a['atlasNodeId'] not in s['citedByDomains']:s['citedByDomains'].append(a['atlasNodeId'])
            if a['chapterSlug'] not in s['citedByChapters']:s['citedByChapters'].append(a['chapterSlug'])
            if fr in statements and not any(x['id']==fr for x in s['citedByStatements']):
                note=dict(id=fr,label=a['label'],chapterSlug=a['chapterSlug'])
                if quote:note['contextQuote']=quote
                s['citedByStatements'].append(note)
    app_notes=defaultdict(list);app_topics=defaultdict(set)
    for n,c in chapters.items():
        doc=docs[n]
        for a in doc.xpath('.//a[@href]'):
            href=a.get('href');fr,rel=origin(n,a)
            clause=txt(paragraph(a));label_text=txt(a);offset=clause.find(label_text)
            q=trim(clause[max(0,offset-35):offset+len(label_text)+55]) if offset>=0 and label_text else trim(clause)
            URL=urlsplit(href); params=parse_qs(URL.query);frag=unquote(URL.fragment)
            if 'chapter' in params:
                ref_counts['chapter_link_occurrences']+=1
                target_n=int(params['chapter'][0])
                if frag.startswith('citation-'):
                    key=frag[len('citation-'):]
                    if key in src:
                        extrel='image_attribution' if key.startswith('img:') else 'author_cites_source'
                        ref_counts['citation_link_occurrences']+=1
                        edge(fr,key,extrel,'explicit_source',q,{'chapter':n,'anchor':frag,'link':href},raw_chapter_link=True)
                        if n==300 and key.startswith('ref:'):
                            h=paragraph(a)
                            app_notes[key].append((all_nodes[fr]['title'],sanitized_html(h),q,fr))
                        continue
                target=scoped.get((target_n,frag)) or (sections.get((target_n,0)) if not frag else None)
                if target:
                    ref_counts['resolved_internal_occurrences']+=1;edge(fr,target,rel,'explicit_source',q,{'chapter':n,'link':href},raw_chapter_link=True)
                else:unres.append((n,href,fr))
            elif 'part' in params:
                ref_counts['part_link_occurrences']+=1
                pn=int(params['part'][0]);target=sections.get((200+pn,0))
                if target:edge(fr,target,rel,'explicit_source',q,{'chapter':n,'link':href})
                else:unres.append((n,href,fr))
            elif href.startswith('#') and not re.match(r'#(?:fnref?\d+|footnotes)',href) and a.get('class') not in ('footnote-ref','footnote-back'):
                ref_counts['nonfootnote_local_link_occurrences']+=1
                target=scoped.get((n,frag))
                if target:edge(fr,target,rel,'explicit_source',q,{'chapter':n,'link':href})
                else:unres.append((n,href,fr))
            elif href.startswith('#'):ref_counts['footnote_link_occurrences']+=1
            elif safe_url(href):
                external_raw['rendered_http_links']+=1
                # Only literal upstream TeX URL/href is a novel inline source, never generated bibliographic display links.
                if href not in raw_url_paths:continue
                if n in (391,392):continue
                key='url:'+hashlib.sha256(href.encode('utf-8')).hexdigest()[:20]
                if key not in src:
                    title=txt(a)
                    if not title or title==href:title=href
                    s=add_source('url',key,dict(title=title,url=href));src[key]=s;inline.append(s)
                url_seen.add((n,href));external_raw['source_verified_inline_occurrences']+=1
                edge(fr,key,'author_cites_source','explicit_source',q,{'chapter':n,'url':href,'sourcePaths':sorted(raw_url_paths[href])})
    # Recover source literal URLs absent from rendered anchors at the exact source chapter only.
    for n,path in source_paths.items():
        for url,paths in sorted(raw_url_paths.items()):
            if path not in paths or (n,url) in url_seen:continue
            key='url:'+hashlib.sha256(url.encode('utf-8')).hexdigest()[:20]
            if key not in src:
                s=add_source('url',key,dict(title=url,url=url));src[key]=s;inline.append(s)
            raw_blocks=raw[n]['blocks'];fromid=sections[n,0]
            for dom,body in raw_blocks.items():
                if url in str(body) and (n,dom) in scoped:fromid=scoped[n,dom];break
            edge(fromid,key,'author_cites_source','explicit_source',url,{'sourcePath':path,'URL':url,'renderedAnchor':False})
            external_raw['raw_only_inline_occurrences']+=1
    # Appendix A topic applicability: author explicitly names these subject headings.
    # Pair the notes at subject/chapter scope, never represent as a theorem citing a source.
    topic_parts={'linear-algebra-and-multivariable-calculus':[4,8,12],'general-topology':[3],'groups-and-commutative-algebra':[2],'calculus':[8],'measure-theory-and-probability':[10,11],'complex-analysis':[9],'category-theory':[17],'quantum-algorithms':[7],'representation-theory':[6],'set-theory':[21,22],'algebraic-topology':[16,18],'algebraic-number-theory':[14,15],'algebraic-geometry':[19,20],'riemann-surfaces':[13]}
    source_topic_parts={'ref:axler':[4],'ref:55a':[4],'ref:55b':[8,12],'ref:manifolds':[8,12]}
    for key,notes in app_notes.items():
        s=src[key]
        s['evanNoteHtml']=''.join(dict.fromkeys(h for t,h,q,fr in notes))
        s['appendixTopicBindings']=[]
        for title,h,q,fr in notes:
            topic=all_nodes[fr]['domId']; applicable_parts=source_topic_parts.get(key,topic_parts.get(topic,[]))
            applicable=[n for n,c in chapters.items() if c['kind']=='chapter' and c['part'] in applicable_parts]
            if key=='ref:gowers':applicable=[n for n in applicable if n in (1,3)]
            domains=sorted({domain[n] for n in applicable if n in domain})
            s['appendixTopicBindings'].append(dict(sectionId=fr,topic=title,atlasNodeIds=domains))
            for did in domains:
                if did not in s['citedByDomains']:s['citedByDomains'].append(did)
            # Explicit topic recommendation attaches to chapter context; distinct evidence avoids pretending
            # an individual statement contains the citation. Multi-topic subsections retain topic provenance.
            for n in applicable:
                chapter_id=sections[n,0]
                if (chapter_id,key,'external','explicit_source') in edge_index:continue
                edge(chapter_id,key,'author_cites_source','explicit_source',q,{'appendixTopicId':fr,'sourcePath':'tex/backmatter/references.tex','scope':'topic_recommendation'})
    book=sections[0,0]
    for s in community:edge(book,s['id'],'community_bridge','community_readme','Original README lists this companion.',{'sourcePath':'README.md','scope':'book'})
    # Vocabulary canonical term links, not inferred proof dependencies.
    terms={}
    for k,v in sorted(raw_voc.items()):
        term=' '.join(v.get('term',k).split());ident=scoped.get((v['n'],v['id']))
        if ident not in statements:continue
        statements[ident]['definesVocab'].append(term)
        if len(term)>=3 and '$' not in term and '\\' not in term and re.search(r'[A-Za-z]',term) and term.casefold() not in {'order','set','map','point','ring'}:terms[term.casefold()]=ident
    pattern=re.compile(r'(?<!\w)('+'|'.join(re.escape(k) for k in sorted(terms,key=lambda x:(-len(x),x)))+r')(?!\w)',re.I)
    for fr,a in statements.items():
        if a['kind'] not in VOCAB_KINDS:continue
        n=int(a['chapterNumber']);el=next((x for x in docs[n].xpath('.//*[@id=$id]',id=a['domId'])),None)
        if el is None:continue
        root=copy.deepcopy(el)
        for d in root.xpath('.//details|.//annotation|.//*[contains(concat(" ",@class," ")," statement-heading ")]'):
            if d.getparent() is not None:d.getparent().remove(d)
        body=txt(root); candidates={}
        for m in pattern.finditer(body):
            term=m[0].casefold();to=terms.get(term)
            if not to or to==fr or positions[to]>=positions[fr]:continue
            if (fr,to,'explicit_internal','explicit_source') in edge_index:continue
            score=(-len(term),m.start(),term)
            if to not in candidates or score<candidates[to][0]:candidates[to]=(score,term,m.start())
        for to,(_,term,start) in sorted(candidates.items(),key=lambda z:z[1][0])[:6]:
            edge(fr,to,'uses_vocab_concept','vocab_auto',trim(body[max(0,start-30):start+len(term)+35]),{'canonicalTerm':term,'definingAnchor':to})
    # Starter routes chosen after verified topology is available (see separate source-bounded config).
    trails_path=ROOT/'scripts/deep_starter_trails.json'
    starters=load(trails_path) if trails_path.exists() else []
    for trail in starters:
        if trail['seedNodeId'] not in all_nodes or not all(i in all_nodes for i in trail['preUnfoldedNodeIds']):raise RuntimeError('Starter trail contains unresolved node '+trail['id'])
        included={trail['seedNodeId'],*trail['preUnfoldedNodeIds']}
        connecting=[e for e in edges if e['from'] in included and e['to'] in included and (trail['type']=='concept' or e['provenance']=='explicit_source')]
        external_ids=set(trail.get('preUnfoldedSourceIds',[]))
        external_edges=[e for e in edges if e['from'] in included and e['to'] in external_ids and e['provenance']=='explicit_source']
        if {e['to'] for e in external_edges}!=external_ids:raise RuntimeError('Starter has no authentic source citation: '+trail['id'])
        trail['evidenceEdgeIds']=[e['id'] for e in connecting+external_edges]
        trail['provenanceSummary']=dict(Counter(e['provenance'] for e in connecting))
        connected={trail['seedNodeId']}
        while True:
            plus=set(connected)
            for e in connecting:
                if e['from'] in connected or e['to'] in connected:plus.update((e['from'],e['to']))
            if plus==connected:break
            connected=plus
        trail['unlinkedWaypoints']=sorted(included-connected)
        if not set(trail['unlinkedWaypoints']).issubset(trail.get('narratedWaypointIds',[])):raise RuntimeError('Starter contains unaudited disconnected nodes: '+trail['id']+str(trail['unlinkedWaypoints']))
        for evidence in trail.get('sourceEvidence',[]):
            source_file=upstream/evidence['path']
            if not source_file.is_file():raise RuntimeError('Missing starter source evidence '+str(source_file))
            if 'excerpt' in evidence and evidence['excerpt'] not in read(source_file):raise RuntimeError('Starter verbatim excerpt mismatch')
    # Sort arrays only where order is not structural; input order and edge IDs remain deterministic.
    for s in src.values():
        s['citedByDomains'].sort();s['citedByChapters'].sort()
        s['citedByStatements'].sort(key=lambda x:(x['chapterSlug'],x['id']))
        s['citationEdgeIds']=[e['id'] for e in edges if e['to']==s['id']]
    internal=[e for e in edges if e['relation'].startswith('cites_in_')]
    vocab=[e for e in edges if e['relation']=='uses_vocab_concept']
    ext=[e for e in edges if e['relation'] in ('author_cites_source','image_attribution','community_bridge')]
    stats=dict(statementNodes=len(statements),explicitEdges=len(internal),vocabEdges=len(vocab),externalCitationEdges=len(ext),backlinkCoveredNodes=sum(bool(a['inExplicit']) for a in statements.values()))
    p=dict(generatedAt=re.sub(r'.*(\d{4})(\d{2})(\d{2})$',r'\1-\2-\3T00:00:00Z',catalog['edition']),sourceCommit=catalog['upstreamCommit'],stats=stats,statements=statements,contexts=contexts,aliases=aliases,edges=edges,starterTrails=starters)
    audit=dict(**stats,typedCounts=dict(counts),contextNodes=len(contexts),rawReferenceCounts=dict(ref_counts),rawExternalCounts=dict(external_raw),rawUniqueTeXUrls=len(raw_url_paths),rawVocabTerms=len(raw_voc),usableVocabTerms=len(terms),authorReferences=len(bibliography),imageAttributions=len(images),communityCompanions=len(community),inlineExternalUrls=len(inline),ignoredSelfLoops=len(discarded),selfLoopEvidence=discarded,duplicateReferenceOccurrences=sum(n-1 for k,n in duplicate.items() if k[2]=='explicit_internal'),explicitRelationCounts=dict(Counter(e['relation'] for e in internal)),contextSourceRefs=sum(e['from'] in contexts for e in internal),contextTargetRefs=sum(e['to'] in contexts for e in internal),unresolvedReferenceOccurrences=unres,ambiguousUnscopedAliases=sorted(ambiguous),sumInExplicit=sum(len(a['inExplicit']) for a in all_nodes.values()),sumOutExplicit=sum(len(a['outExplicit']) for a in all_nodes.values()),sourceCommit=catalog['upstreamCommit'])
    source_edges=[e for e in edges if e['sourceOccurrenceCount']]
    audit['totalResolvedLinkOccurrences']=ref_counts['chapter_link_occurrences']
    audit['primaryStatementNodes']=len(statements)
    audit['attachedProofAndAnswerBlocks']=sum(counts[k] for k in AUX)
    # Bibliography and image credits use a plain "statement" CSS wrapper,
    # but are separately typed external source entries, not mathematical blocks.
    audit['untypedSourceWrappers']=counts['untyped_wrappers']
    audit['typedSourceBlocks']=sum(v for k,v in counts.items() if k!='untyped_wrappers')
    audit['uniqueInternalStatementEdges']=sum(e['from'] in statements and e['to'] in statements and e['relation'].startswith('cites_in_') for e in source_edges)
    audit['uniqueInternalStructuralEdges']=sum(e['relation'].startswith('cites_in_') and not (e['from'] in statements and e['to'] in statements) for e in source_edges)
    audit['uniqueBibliographyAndImageCitationEdges']=sum(e['relation'] in ('author_cites_source','image_attribution') for e in source_edges)
    audit['deduplicatedRepeatedOccurrences']=sum(e['sourceOccurrenceCount']-1 for e in source_edges)
    audit['selfOrContainedLinksOmitted']=sum(x['rawChapterLink'] for x in discarded)
    audit['conservationTotal']=sum(audit[k] for k in ('uniqueInternalStatementEdges','uniqueInternalStructuralEdges','uniqueBibliographyAndImageCitationEdges','deduplicatedRepeatedOccurrences','selfOrContainedLinksOmitted'))
    audit['printedBibliographyLabels']=len(printed['labels']);audit['printedBibliographyProvenance']=printed['provenance'];audit['printedBibliographySourceSha256']=printed['sha256']
    audit['attachmentOwnershipCounts']=dict(Counter(b['ownershipEvidence'] for a in all_nodes.values() for b in a.get('attachedBlocks',[])))
    audit['sourceLiteralUrlsNotIndexed']=[dict(url=url,sourcePaths=sorted(paths)) for url,paths in sorted(raw_url_paths.items()) if not any(s.get('url')==url for s in src.values())]
    audit['danglingEdges']=sum(e['from'] not in all_nodes or e['to'] not in all_nodes and e['to'] not in src for e in edges)
    if not (audit['primaryStatementNodes']+audit['attachedProofAndAnswerBlocks']==audit['typedSourceBlocks'] and audit['untypedSourceWrappers']==len(bibliography)+len(images) and audit['totalResolvedLinkOccurrences']==audit['conservationTotal'] and audit['sumInExplicit']==audit['sumOutExplicit']==len(internal) and not unres and not audit['danglingEdges'] and len(community)==2):
        raise RuntimeError('Source conservation failed: '+str(audit))
    audit['invalidMathML']=0
    for node in all_nodes.values():
        try:etree.fromstring(('<root>'+node['mathmlSnippetHtml']+'</root>').encode())
        except etree.XMLSyntaxError:
            # Escaped text in leading fragments is mandatory, not silently omitted.
            raise RuntimeError('Invalid sanitized snippet '+node['id'])
    source_payload=dict(authorReferences=bibliography,communityCompanions=community,inlineExternalUrls=inline,imageAttributions=images)
    audit['sourceUrlFidelity']=source_url_fidelity(upstream,source_payload)
    dump('graph-deep.json',p)
    (OUT/'graph-deep.json.gz').write_bytes(gzip.compress((OUT/'graph-deep.json').read_bytes(),compresslevel=9,mtime=0))
    dump('sources.json',source_payload);dump('graph-deep-audit.json',audit)
    print(json.dumps({k:v for k,v in audit.items() if k not in ('selfLoopEvidence','unresolvedReferenceOccurrences','ambiguousUnscopedAliases')},ensure_ascii=True))
if __name__=='__main__':main()
