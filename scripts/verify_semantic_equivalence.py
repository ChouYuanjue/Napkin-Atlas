"""Independent receipt for a source-identical Napkin cold rebuild.

Usage:
  python verify_semantic_equivalence.py --baseline-site PATH --candidate-site PATH --out FILE

Compares the ordered mathematical expressions using the original TeX annotations
and SVG fallback alt text. The only math normalization is whitespace immediately
after the two exact named angle-delimiter commands. Normal prose/structure comparison
uses Unicode NFC and layout-whitespace normalization. No source words are invented.
"""
import argparse,hashlib,json,re,unicodedata
from collections import Counter
from pathlib import Path
from lxml import html
def sha(b):return hashlib.sha256(b).hexdigest()
def jsonsha(x):return sha(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode('utf8'))
def plain(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s or '')).strip()
def delimiter_tex(s):
    # A TeX macro-name separator is not mathematical content. This exact repair
    # changes \langlex to \langle x, avoiding an undefined command.
    return re.sub(r'\\(langle|rangle)\s*',r'\\\1',s or '')
def inspect_fragment(path):
    raw=path.read_bytes();d=html.fragment_fromstring(raw.decode('utf8'),create_parent='div')
    maths=[];representations=[];diagrams=[];native=0;fallback=0
    def math_text(e):
        a=e.xpath('.//*[local-name()="annotation" and @encoding="application/x-tex"]')
        if not a:raise RuntimeError('A native MathML expression lacks a source annotation: '+path.name)
        return a[0].text_content()
    def image_type(e):return set(e.get('class','').split())
    for e in d.iter():
        if e.tag=='math':
            native+=1;maths.append(math_text(e));representations.append('native_mathml')
        elif e.tag=='img':
            cl=image_type(e);alt=e.get('alt','')
            if cl.intersection({'typeset-inline','typeset-display'}):
                fallback+=1;maths.append(alt);representations.append('svg_formula')
            elif 'typeset-diagram' in cl:diagrams.append(alt)
            elif 'Napkin-' in (e.get('src') or ''):diagrams.append(alt)
    def semantic(e):
        tag=e.tag
        if tag=='math':return ' ⟦MATH:'+delimiter_tex(math_text(e))+'⟧ '
        if tag=='img':
            cl=image_type(e)
            if cl.intersection({'typeset-inline','typeset-display'}):return ' ⟦MATH:'+delimiter_tex(e.get('alt'))+'⟧ '
            if 'typeset-diagram' in cl:return ' ⟦DIAGRAM:'+plain(e.get('alt'))+'⟧ '
            return ' ⟦IMG:'+plain(e.get('alt'))+'⟧ '
        if tag=='annotation':return ''
        boundary=' ' if tag in {'p','div','li','h1','h2','h3','h4','br','figure','section','summary','details','ul','ol','table','tr','td'} else ''
        return (e.text or '')+''.join(semantic(x)+(x.tail or '') for x in e)+boundary
    return dict(fileSha256=sha(raw),native=native,fallback=fallback,maths=maths,representations=representations,diagrams=diagrams,semanticText=plain(semantic(d)))
def edition(site):
    p=site/'catalog.json';j=json.loads(p.read_text(encoding='utf8'))
    return dict(edition=j['edition'],upstreamCommit=j['upstreamCommit'],catalogSha256=sha(p.read_bytes()),fullPdfSha256=j['sourceHash'],pageCount=j['physicalPages'],chapterCount=j['numberedChapters'],moduleCount=len(j['chapters']))
def main():
    p=argparse.ArgumentParser(__doc__);p.add_argument('--baseline-site',required=True,type=Path);p.add_argument('--candidate-site',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
    baseline=a.baseline_site/'semantic';candidate=a.candidate_site/'semantic';left={p.name:p for p in baseline.glob('ch-*.fragment.html')};right={p.name:p for p in candidate.glob('ch-*.fragment.html')}
    assert set(left)==set(right),{'missing':sorted(left.keys()-right.keys()),'extra':sorted(right.keys()-left.keys())}
    oldtot=Counter();newtot=Counter();rows=[];differences=[];math_fail=[];text_fail=[];diagram_fail=[];raw_diffs=0;changes=Counter()
    for name in sorted(left):
        b=inspect_fragment(left[name]);c=inspect_fragment(right[name]);bm=list(map(delimiter_tex,b['maths']));cm=list(map(delimiter_tex,c['maths']))
        if bm!=cm:math_fail.append(name)
        if b['semanticText']!=c['semanticText']:text_fail.append(name)
        if b['diagrams']!=c['diagrams']:diagram_fail.append(name)
        nraw=sum(x!=y for x,y in zip(b['maths'],c['maths']));raw_diffs+=nraw
        for x,y in zip(b['representations'],c['representations']):
            if x!=y:changes[x+'->'+y]+=1
        oldtot.update(nativeMathML=b['native'],formulaSVG=b['fallback'],mathExpressions=len(b['maths']),vectorDiagrams=len(b['diagrams']))
        newtot.update(nativeMathML=c['native'],formulaSVG=c['fallback'],mathExpressions=len(c['maths']),vectorDiagrams=len(c['diagrams']))
        if b['native']!=c['native'] or b['fallback']!=c['fallback']:
            differences.append(dict(module=name,oldNative=b['native'],newNative=c['native'],oldFallback=b['fallback'],newFallback=c['fallback']))
        rows.append(dict(module=name,baselineFragmentSha256=b['fileSha256'],candidateFragmentSha256=c['fileSha256'],orderedMathCount=len(bm),orderedMathBaselineSha256=jsonsha(bm),orderedMathCandidateSha256=jsonsha(cm),orderedDiagramCount=len(b['diagrams']),orderedDiagramBaselineSha256=jsonsha(b['diagrams']),orderedDiagramCandidateSha256=jsonsha(c['diagrams']),normalTextBaselineSha256=sha(b['semanticText'].encode('utf8')),normalTextCandidateSha256=sha(c['semanticText'].encode('utf8')),rawAnnotationOrAltChanges=nraw))
    result=dict(verification='source_math_and_visible_text_equivalence',baseline=edition(a.baseline_site),candidate=edition(a.candidate_site),totalModules=len(rows),baselineCounts=dict(oldtot),candidateCounts=dict(newtot),mathRepresentationChanges=dict(changes),rawTexAnnotationOrAltChanges=raw_diffs,mathNormalization='Only whitespace immediately following exact named TeX angle delimiters langle/rangle; no general TeX whitespace stripping.',textNormalization='Replace MathML and formula SVGs with the same normalized source TeX token, keep all other visible text and diagram source/alt text, normalize Unicode NFC and layout whitespace.',orderedMathMismatchModules=math_fail,orderedDiagramMismatchModules=diagram_fail,normalizedSemanticTextMismatchModules=text_fail,representationDeltaModules=differences,modules=rows,passed=not (math_fail or text_fail or diagram_fail))
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:v for k,v in result.items() if k!='modules'},ensure_ascii=False,indent=2))
    if not result['passed']:raise SystemExit('Semantic equivalence failed')
if __name__=='__main__':main()
