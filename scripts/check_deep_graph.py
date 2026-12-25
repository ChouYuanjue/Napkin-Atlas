"""Independent static gate for the connected edition's source-backed artifacts."""
from pathlib import Path
from lxml import html,etree
from collections import Counter
from urllib.parse import urlsplit
import argparse,gzip,hashlib,json,re,subprocess,sys
ROOT=Path(__file__).resolve().parents[1];SITE=ROOT/'site';DATA=SITE/'edition/data'
def read(p):return p.read_text(encoding='utf8')
def load(p):return json.loads(read(p))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--rebuild',action='store_true');ap.add_argument('--upstream',type=Path,default=ROOT.parent/'NapkinSourceBrief/original-book');ap.add_argument('--bbl',type=Path);args=ap.parse_args()
    artifacts=[DATA/n for n in ('graph-deep.json','graph-deep.json.gz','graph-deep-audit.json','sources.json')]
    if args.rebuild:
        before=[hashlib.sha256(p.read_bytes()).hexdigest() for p in artifacts]
        command=[sys.executable,str(ROOT/'scripts/build_deep_graph.py'),'--upstream',str(args.upstream)]
        if args.bbl:command+=['--bbl',str(args.bbl)]
        subprocess.run(command,cwd=ROOT,check=True)
        assert before==[hashlib.sha256(p.read_bytes()).hexdigest() for p in artifacts], 'Build artifacts not deterministic'
    g=load(artifacts[0]);a=load(artifacts[2]);sources=load(artifacts[3]);assert gzip.decompress(artifacts[1].read_bytes())==artifacts[0].read_bytes()
    S=g['statements'];C=g['contexts'];N=S|C;assert not S.keys()&C.keys()
    source_entries=[s for group in sources.values() for s in group]
    X={s['id']:s for s in source_entries};assert len(X)==len(source_entries)
    E={e['id']:e for e in g['edges']};assert len(E)==len(g['edges'])
    pinned=g['sourceCommit']=='905d550127c20da701c079abf5a248a77bfa6235'
    assert len(S)==a['primaryStatementNodes']
    assert sum(len(n.get('attachedBlocks',[])) for n in N.values())==a['attachedProofAndAnswerBlocks']
    if pinned:assert len(S)==2705 and a['attachedProofAndAnswerBlocks']==650
    assert not any(v['kind'] in ('proof','subproof','hint','sol') for v in S.values())
    assert len(sources['authorReferences'])==a['authorReferences'] and len(sources['imageAttributions'])==a['imageAttributions'] and len(sources['communityCompanions'])==a['communityCompanions']
    classes=Counter(x['accessKind'] for x in sources['authorReferences'])
    assert sum(bool(x.get('printedBibliographyLabel')) for x in sources['authorReferences'])==a['printedBibliographyLabels']
    if pinned:
        assert len(sources['authorReferences'])==32 and len(sources['imageAttributions'])==18 and len(sources['communityCompanions'])==2 and classes['course_notes']==4
        assert all(x.get('editor')=='Evan Chen' for x in sources['authorReferences'] if x['accessKind']=='course_notes')
        assert X['ref:vakil']['bibKey']=='[Va17]' and X['ref:gowers']['bibKey']=='[Go11]' and X['img:snsd']['accessKind']=='dead_in_source'
        assert a['printedBibliographyLabels']==29
    for u in X.values():
        if 'url' in u:assert urlsplit(u['url']).scheme in ('https','http') and urlsplit(u['url']).netloc
        for e in u['citationEdgeIds']:assert E[e]['to']==u['id']
        for node in u['citedByStatements']:assert node['id'] in S and S[node['id']]['chapterSlug']==node['chapterSlug']
    doc_ids={};typed=0;untyped=0;raw_refs=0
    for f in sorted((SITE/'semantic').glob('*.fragment.html')):
        c=int(re.search(r'ch-(\d+)',f.name)[1]);doc=html.fromstring('<article>'+read(f)+'</article>')
        doc_ids[str(c)]=set(doc.xpath('.//*[@id]/@id'))
        for x in doc.xpath('.//*[contains(concat(" ",@class," ")," statement ")]'):
            if len(x.get('class','').split())>1:typed+=1
            else:
                untyped+=1
                assert c in (390,391) and (x.get('id') or '').startswith('citation-') and x.get('id')[9:] in X,(c,x.get('id'))
        raw_refs+=len(doc.xpath('.//a[starts-with(@href,"?chapter=")]'))
    assert typed==len(S)+a['attachedProofAndAnswerBlocks']==a.get('typedSourceBlocks',typed)
    assert untyped==a.get('untypedSourceWrappers',a['typedCounts'].get('untyped_wrappers',0))==len(sources['authorReferences'])+len(sources['imageAttributions'])
    if pinned:assert typed==3355 and raw_refs==1218
    assert a['conservationTotal']==a['totalResolvedLinkOccurrences']==raw_refs
    assert sum(a[k] for k in ('uniqueInternalStatementEdges','uniqueInternalStructuralEdges','uniqueBibliographyAndImageCitationEdges','deduplicatedRepeatedOccurrences','selfOrContainedLinksOmitted'))==raw_refs
    assert sum(e['sourceOccurrenceCount'] for e in E.values())+a['selfOrContainedLinksOmitted']==raw_refs
    assert not a['danglingEdges'] and not a['unresolvedReferenceOccurrences'] and not a['invalidMathML']
    assert all(v in N for v in g['aliases'].values())
    for id,n in N.items():
        assert id==n['id']
        if n['domId']:assert n['domId'] in doc_ids[n['chapterNumber']],(id,n['domId'])
        if n['anchorId']:assert n['anchorId'] in doc_ids[n['chapterNumber']],(id,n['anchorId'])
        for att in n.get('attachedBlocks',[]):assert g['aliases'][n['chapterSlug']+'#'+att['domId']]==id
        assert (SITE/'read'/n['chapterSlug']/'index.html').exists(),n['chapterSlug']
        snippet=etree.fromstring(('<root>'+n['mathmlSnippetHtml']+'</root>').encode('utf8'))
        assert not snippet.xpath("//*[local-name()='script' or local-name()='iframe' or local-name()='object']")
        assert all(not attr.lower().startswith('on') for x in snippet.iter() for attr in x.attrib)
        for m in snippet.xpath("//*[local-name()='math']"):assert len(m)>0 or m.text
        for k in ('outExplicit','inExplicit','outVocab','inVocab','externalEdgeIds'):
            assert len(n[k])==len(set(n[k]))
            for ekey in n[k]:
                e=E[ekey]
                assert e['from' if k.startswith('out') or k=='externalEdgeIds' else 'to']==id
    I=[e for e in E.values() if e['relation'].startswith('cites_in_')]
    assert len({(e['from'],e['to']) for e in I})==len(I)
    assert len(I)==a['sumInExplicit']==a['sumOutExplicit']==sum(len(n['outExplicit']) for n in N.values())==sum(len(n['inExplicit']) for n in N.values())
    for e in E.values():
        assert e['from'] in N and e['to'] in (N|X) and e['from']!=e['to']
        assert 0<=e['sourceOccurrenceCount']<=e['occurrences'] and e['relation'] in e['relations']
        fr=N[e['from']]
        if e['relation'].startswith('cites_in_'):assert e['id'] in fr['outExplicit'] and e['id'] in N[e['to']]['inExplicit'] and e['provenance']=='explicit_source'
        elif e['relation']=='uses_vocab_concept':assert e['id'] in fr['outVocab'] and e['id'] in N[e['to']]['inVocab'] and e['provenance']=='vocab_auto' and len(fr['outVocab'])<=6
        else:assert e['id'] in fr['externalEdgeIds'] and e['to'] in X
    trails=g['starterTrails'];assert [t['type'] for t in trails]==['explicit','explicit','explicit','concept']
    for t in trails:
        pool={t['seedNodeId'],*t['preUnfoldedNodeIds'],*t.get('preUnfoldedSourceIds',[])}
        assert pool.issubset(N|X)
        connected={t['seedNodeId']}
        while True:
            plus=set(connected)
            for k in t['evidenceEdgeIds']:
                e=E[k];assert e['from'] in pool and e['to'] in pool
                if t['type']=='explicit':assert e['provenance']=='explicit_source'
                if e['from'] in connected or e['to'] in connected:plus.update((e['from'],e['to']))
            if plus==connected:break
            connected=plus
        assert pool-connected==set(t['unlinkedWaypoints'])
        if t['type']=='explicit':assert not t['unlinkedWaypoints'] and not t['autoConcept']
        else:
            assert t['autoConcept'] and set(t['unlinkedWaypoints']).issubset(t.get('narratedWaypointIds',[]))
            if pinned:assert t['unlinkedWaypoints']==['ch-3-stmt-9'] and t['waypointNodeIds'][1]=='ch-3-stmt-9'
    if pinned:assert any(e['from']=='prob:akizuki' and e['to']=='prob:artinian' for e in I)
    if pinned:assert any(e['from']=='prob:artinian' and e['to']=='prob:akizuki' for e in I)
    if pinned:assert any(e['from']=='sec:example_spec_Zc60' and e['to']=='ref:vakil' for e in E.values())
    for k in (('prop:prime_quotient','sec:example_spec_Zc60','ch-83-stmt-9') if pinned else ()):
        text=' '.join(etree.fromstring(('<root>'+N[k]['mathmlSnippetHtml']+'</root>').encode()).xpath('.//text()[not(ancestor::*[local-name()="annotation"])]'))
        assert 'is a ring and is a ring and' not in text and 'a scheme with three points , a scheme with three points' not in text and 'away from away' not in text,(k,text)
    print(json.dumps(dict(primary=len(S),attached=a['attachedProofAndAnswerBlocks'],resolved_occurrences=raw_refs,internal_pairs=len(I),vocab=g['stats']['vocabEdges'],external=g['stats']['externalCitationEdges'],sources=len(X),starter_trails=len(trails),gzip_bytes=artifacts[1].stat().st_size,deterministic_rebuild=args.rebuild),ensure_ascii=True))
if __name__=='__main__':main()
