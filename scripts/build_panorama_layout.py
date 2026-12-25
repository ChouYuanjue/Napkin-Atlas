"""Deterministic source-derived Full Napkin Panorama compiler.

No force simulation. The 19 territory centres preserve the already reviewed Topic Map
cartography. Statements are ordered by their actual DOM anchors in book reading order.
The supplied graph is never modified; explicit graph endpoints remain exact.
"""
from __future__ import annotations
from pathlib import Path
from html.parser import HTMLParser
from functools import lru_cache
import argparse, collections, hashlib, gzip, json, math, itertools
W,H=14400,9600
# Exact approved v1/v3 Topic Map centroid order, scaled to monumental world.
CENTERS={'set-theory':(130,75),'abs-alg':(410,75),'lin-alg':(690,75),'quantum':(970,115),'topology':(1250,75),'grp-act':(130,255),'rep-th':(690,255),'calc':(1530,235),'grp-classif':(130,435),'cat-th':(410,435),'diff-geo':(1110,435),'cmplx-ana':(1530,435),'measure-pr':(1350,615),'alg-geo-1':(130,795),'alg-top-1':(530,795),'alg-nt-1':(950,795),'alg-geo-2-3':(130,975),'alg-top-2':(530,975),'alg-nt-2':(950,975)}
KINDS=['theorem','lemma','proposition','corollary','definition','example','remark','moral','problem','sproblem','dproblem','ques','exercise','fact','claim','abuse','step','remark*']
PITCH=58; VPITCH=49; PLATE_GAP=36; DOMAIN_PAD=44; PLATE_PAD=22; PLATE_HEAD=66
# Ceiling of actual bundled IBM Plex Sans 600 11px Canvas2D title-pill widths,
# measured including 10px padding. Conservative screen-space fit audit (no font dependency).
OVERVIEW_TITLE_WIDTHS={'set-theory':65,'abs-alg':96,'lin-alg':85,'quantum':96,'topology':56,'grp-act':83,'rep-th':71,'calc':54,'grp-classif':113,'cat-th':94,'diff-geo':94,'cmplx-ana':101,'measure-pr':94,'alg-geo-1':89,'alg-top-1':86,'alg-nt-1':83,'alg-geo-2-3':90,'alg-top-2':91,'alg-nt-2':88}
LABEL_VIEWPORT=(1280,744) # real stage: viewport 1280×800 minus 56px header
def overview_label_geometry(domains,auxiliary,plates):
    # Match fit() and actual drawTerritories() CSS pixel rectangles. Own territory
    # is intentionally exempt, but *all* chapter plates (including own) are checked.
    width,height=LABEL_VIEWPORT;z=min((width-46)/W,(height-106-78)/H);cy=H/2+(78-106)/(2*z)
    def screen(r):return [(r[0]-W/2)*z+width/2,(r[1]-cy)*z+height/2,r[2]*z,r[3]*z]
    terr=[(d['id'],screen(d['rect'])) for d in domains]+[(a['title'],screen(a['rect'])) for a in auxiliary]
    plate=[(str(p['n']),screen(p['rect'])) for p in plates]
    labels=[]
    for d in domains:
        x,y,w,h=screen(d['rect']);tw=OVERVIEW_TITLE_WIDTHS[d['id']];ty=y-7 if y-7>=20 else y+7
        labels.append((d['id'],[x+w/2-tw/2,ty-8,tw,16]))
    x,y,w,h=screen(auxiliary[0]['rect']);lw=max(150,min(200,w))
    labels.append((auxiliary[0]['title'],[min(x+w-lw,width-lw-3),y-39,lw,36]))
    x,y,w,h=screen(auxiliary[1]['rect'])
    labels.append((auxiliary[1]['title'],[x+2,y+1,150,14]))
    conflicts=[]
    for i,(name,r) in enumerate(labels):
        for n,t in terr:
            if n!=name and geom_overlap(r,t,.5):conflicts.append([name,'territory',n])
        for n,t in plate:
            if geom_overlap(r,t,.5):conflicts.append([name,'chapter',n])
        for n,t in labels[:i]:
            if geom_overlap(r,t,.5):conflicts.append([name,'label',n])
    framing=labels[-1][1];clearance={n:round(framing[1]-r[1]-r[3],3) for n,r in terr if n in ('alg-top-2','alg-geo-2-3')}
    return conflicts,clearance,[{'title':n,'rect':[round(v,3) for v in r]} for n,r in labels]

class Addresses(HTMLParser):
    def __init__(self):super().__init__();self.order={};self.seq=0
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k=='id' and v is not None:
                self.order.setdefault(v,self.seq)
                self.seq+=1
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def fmt(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True),encoding='utf8')
def geom_overlap(a,b,gap=0):
    return a[0]<b[0]+b[2]+gap and b[0]<a[0]+a[2]+gap and a[1]<b[1]+b[3]+gap and b[1]<a[1]+a[3]+gap
def shelf(chapters,width,count):
    """Exact contiguous chapter order. Find minimum-height shelves via dynamic programming."""
    specs=[]
    for i in range(len(chapters)):
        a=[]
        for j in range(i+1,len(chapters)+1):
            block=chapters[i:j]
            found=None
            for rows in range(1,100):
                cols=[max(3,math.ceil(max(1,count[k])/rows)) for k in block]
                ws=[2*PLATE_PAD+PITCH*c for c in cols]
                used=sum(ws)+PLATE_GAP*(len(block)-1)
                if used<=width:
                    hs=[PLATE_HEAD+2*PLATE_PAD+max(1,math.ceil(count[k]/c))*VPITCH for k,c in zip(block,cols)]
                    found=(max(hs),used,[(k,c,w,h) for k,c,w,h in zip(block,cols,ws,hs)])
                    break
            if found:a.append((j,found))
        specs.append(a)
    @lru_cache(None)
    def solve(i):
        if i==len(chapters):return 0,[]
        opts=[]
        for j,s in specs[i]:
            h,rem=solve(j);opts.append((s[0]+h+(PLATE_GAP if rem else 0),[s]+rem))
        if not opts:return 10**9,[]
        return min(opts,key=lambda a:(a[0],len(a[1])))
    return solve(0)
def build(site):
    g=rd(site/'edition/data/graph-deep.json');catalog=rd(site/'catalog.json');atlas=rd(site/'edition/atlas/graph.json');sources=rd(site/'edition/data/sources.json')
    stm=g['statements'];contexts=g['contexts'];source_idx={s['id']:s for k in ('authorReferences','communityCompanions','inlineExternalUrls','imageAttributions') for s in sources[k]}
    source_order={};bychapter=collections.defaultdict(list)
    for id,n in stm.items():bychapter[int(n['chapterNumber'])].append((id,n))
    for c in catalog['chapters']:
        n=c['n'];path=site/f'semantic/ch-{n}.fragment.html';p=Addresses();p.feed(path.read_text(encoding='utf8'));source_order[n]=p.order
    for n,items in bychapter.items():
        for id,a in items:
            if a.get('domId') not in source_order[n] and id not in source_order[n]:raise ValueError(f'No source anchor {n} {id} {a.get("domId")}')
        items.sort(key=lambda item:(source_order[n].get(item[1].get('domId'),source_order[n].get(item[0],10**8)),item[0]))
    cby={c['n']:c for c in catalog['chapters']}
    dby={n['id']:n for n in atlas['nodes']};assert set(dby)==set(CENTERS), 'Upstream domain shape changed; reviewed layout must be updated'
    assignments={n:did for did,node in dby.items() for n in node['chapters']}
    ch_count=collections.Counter({n:len(v) for n,v in bychapter.items()})
    degree=collections.Counter()
    internal_ids=set(stm)|set(contexts)
    explicit=[e for e in g['edges'] if e['from'] in internal_ids and e['to'] in internal_ids and e['provenance']=='explicit_source']
    for e in explicit:
        degree[e['from']]+=1;degree[e['to']]+=1
    domains=[];plates=[];nodes=[];positions={};pby={};dbox={}
    def add_plates(rows,dx,dy,outer_width,di):
        y=dy
        for row_index,(row_h,row_w,entries) in enumerate(rows):
            # Leave the actual first-shelf empty space at top-left of Book Framing
            # for Neon’s approved inside title. All chapter/node order stays exact.
            x=dx+(outer_width-row_w if di==-4 and row_index==0 else (outer_width-row_w)//2)
            for cn,cols,pw,ph in entries:
                ch=cby[cn];plate={'n':cn,'title':ch['title'],'rect':[x,y,pw,ph],'domain':di,'start':len(nodes),'count':len(bychapter[cn]),'slug':next((v.get('chapterSlug') for _,v in bychapter[cn]),next((v.get('chapterSlug') for v in contexts.values() if int(v['chapterNumber'])==cn),''))}
                pby[cn]=plate;plates.append(plate)
                for k,(id,n) in enumerate(bychapter[cn]):
                    xx=x+PLATE_PAD+(k%cols)*PITCH+PITCH//2;yy=y+PLATE_HEAD+PLATE_PAD+(k//cols)*VPITCH+VPITCH//2
                    rad=min(15,7+round(math.log2(degree[id]+1)*2.1));kind=KINDS.index(n['kind'])
                    flags=(1 if n['kind']=='sproblem' else 0)|(2 if n['kind']=='moral' else 0)
                    nodes.append([id,xx,yy,rad,kind,cn,degree[id],flags,n.get('number',''),n.get('title',''),n.get('anchorId') or n.get('domId') or id]);positions[id]=[xx,yy,di,cn,len(nodes)-1]
                x+=pw+PLATE_GAP
            y+=row_h+PLATE_GAP
    for i,(did,(cx,cy)) in enumerate(CENTERS.items()):
        chapters=sorted(n for n,d in assignments.items() if d==did);count=sum(ch_count[n] for n in chapters)
        # Largest common territory slot still leaves >=260 units between adjacent chart centroids.
        # Vary width only by actual deterministic packing; no runtime simulation.
        max_width=2100
        candidates=[]
        for w0 in range(1320,2053,24):
            h,rows=shelf(chapters,w0,ch_count)
            if rows and h+DOMAIN_PAD*2+55<=1230:
                widest=max(r[1] for r in rows);real_w=widest+DOMAIN_PAD*2
                real_h=h+DOMAIN_PAD*2+55
                # Compact territory, avoiding narrow tall slivers; prefer stable area first.
                candidates.append((real_w*real_h,abs(real_w-1.5*real_h),real_w,real_h,rows,w0))
        if not candidates:
            h,rows=shelf(chapters,max_width-2*DOMAIN_PAD,ch_count);raise ValueError(f'Domain {did} cannot fit: {max_width} × {h+DOMAIN_PAD*2+55}')
        _,_,dw,dh,rows,inner=min(candidates,key=lambda r:(r[0],r[1],r[2],r[3]))
        cc=(round(cx*8.55),round(cy*8.42));dx=cc[0]-dw//2;dy=cc[1]-dh//2
        rect=[dx,dy,dw,dh];domains.append({'id':did,'title':dby[did]['label'],'rect':rect,'centroid':[dx+dw//2,dy+dh//2],'count':count,'chapters':chapters,'entry':bool(dby[did].get('entry'))});dbox[i]=rect
        add_plates(rows,dx+DOMAIN_PAD,dy+DOMAIN_PAD+55,dw-2*DOMAIN_PAD,i)
    # Explicitly label omitted probability chapters in their own dashed supplemental territory.
    auxiliary=[]
    groups=[
        ([40,41,42], 'Probability (Part XI · Ch. 40–42)', 'Not mapped in digraph.tex', 10300,6250,1320),
        ([c['n'] for c in catalog['chapters'] if c['n'] not in assignments and c['n'] not in (40,41,42)], 'Book Framing & Appendices', 'Front matter, Sales pitches & appendices', 80,9080,6940)
    ]
    for aux_idx,(group,label,subtitle,x,y,width) in enumerate(groups):
        h,rows=shelf(group,width-2*DOMAIN_PAD,ch_count)
        rect=[x,y,width,h+DOMAIN_PAD*2+55];auxiliary.append({'title':label,'subtitle':subtitle,'rect':rect,'chapters':group})
        add_plates(rows,x+DOMAIN_PAD,y+DOMAIN_PAD+55,width-2*DOMAIN_PAD,-3-aux_idx)
    # Context endpoints are exact source anchors projected *within* their chapter plate.
    # They are never presented as primary statements; preserve IDs for provenance and selection paths.
    ctxpoints=[]
    for id,n in sorted(contexts.items()):
        cn=int(n['chapterNumber']);plate=pby[cn];x,y,w,h=plate['rect']
        if n['kind']=='chapter': xx,yy=x+w//2,y+PLATE_HEAD//2
        else:
            order=source_order[cn];pos=order.get(n.get('domId'),order.get(n.get('anchorId'),order.get(id,0)))
            st=bychapter[cn]
            if st:
                _,sid=min((abs(order.get(a.get('domId'),order.get(k,0))-pos),k) for k,a in st)
                sx,sy,_,_,_=positions[sid];xx,yy=sx,sy-22
            else:xx,yy=x+w//2,y+PLATE_HEAD//2
        ctxpoints.append([id,xx,yy,cn,n.get('kind','section'),n.get('title',''),n.get('anchorId') or n.get('domId') or id]);positions[id]=[xx,yy,plate['domain'],cn,len(nodes)+len(ctxpoints)-1]
    external=[]
    for i,s in enumerate([*sources['authorReferences'],*sources['communityCompanions']]):
        xx=7240+(i%17)*410;yy=9215+(i//17)*195
        external.append([s['id'],xx,yy,s.get('title',''),s.get('authors',''),s.get('bibKey','')]);positions[s['id']]=[xx,yy,-2,0,len(nodes)+len(ctxpoints)+len(external)-1]
    def center(rect):return [rect[0]+rect[2]//2,rect[1]+rect[3]//2]
    def port(A,B,rect):
        # At a facing territory boundary, exact source endpoints converge into a shared corridor.
        dx,dy=B[0]-A[0],B[1]-A[1];r=rect
        t=min((r[2]/2+105)/max(abs(dx),1),(r[3]/2+105)/max(abs(dy),1),.55)
        return round(A[0]+dx*t),round(A[1]+dy*t)
    relations=sorted({e['relation'] for e in g['edges']})
    packed=[];missing_external=[]
    for e in g['edges']:
        f,t=e['from'],e['to']
        if f not in positions or t not in positions:
            if e['relation'] in ('author_cites_source','image_attribution','community_bridge'):missing_external.append(e['id']);continue
            raise ValueError(f"Nonexternal edge missing coordinate {e['id']} {f} -> {t}")
        A,B=positions[f],positions[t];ext=t in source_idx or f in source_idx
        # Preserve graph IDs and underlying citing->cited direction; UI uses prerequisite->dependent.
        kind=2 if ext else 1 if e['provenance']=='vocab_auto' else 0
        a,b=(A,B) if ext else (B,A)
        ca=center(dbox[a[2]]) if a[2]>=0 else a[:2]
        cb=center(dbox[b[2]]) if b[2]>=0 else b[:2]
        if a[2]>=0 and b[2]>=0 and a[2]!=b[2]:
            ma,mb=port(ca,cb,dbox[a[2]]),port(cb,ca,dbox[b[2]])
            ctrl=[*ma,*mb]
        else:
            dx,dy=b[0]-a[0],b[1]-a[1];bend=min(170,max(28,abs(dx)*.16+abs(dy)*.10))
            ctrl=[round(a[0]+dx/3),round(a[1]+dy/3-bend),round(a[0]+dx*2/3),round(a[1]+dy*2/3-bend)]
        packed.append([a[4],b[4],*ctrl,kind,relations.index(e['relation']),e['id']])
    # Explicit rendered membership is retained per shared hierarchical route. At overview
    # LOD the route is painted once per actual territory pair, not hundreds of coincident strokes.
    territory_rect=dict(dbox)
    for i,a in enumerate(auxiliary):territory_rect[-3-i]=a['rect']
    territory_rect[-2]=[7060,9115,7000,400]
    territory_at={p[4]:p[2] for p in positions.values()}
    route_groups=collections.defaultdict(list)
    for i,e in enumerate(packed):
        a,b=territory_at[e[0]],territory_at[e[1]]
        if a!=b:route_groups[(e[6],a,b)].append(i)
    bundles=[]
    for (kind,a,b),members in sorted(route_groups.items()):
        A,B=center(territory_rect[a]),center(territory_rect[b]);dx,dy=B[0]-A[0],B[1]-A[1]
        pa,pb=port(A,B,territory_rect[a]),port(B,A,territory_rect[b])
        start=(round((A[0]+pa[0])/2),round((A[1]+pa[1])/2));end=(round((B[0]+pb[0])/2),round((B[1]+pb[1])/2))
        # A common territory-pair corridor keeps true source arcs visually bundled.
        bundles.append([kind,a,b,*start,*pa,*pb,*end,members])
    def count_over(rects,gap=0):
        return [(i,j) for i,a in enumerate(rects) for j,b in enumerate(rects[:i]) if geom_overlap(a,b,gap)]
    po=count_over([p['rect'] for p in plates]);do=count_over([d['rect'] for d in domains],260);ao=count_over([d['rect'] for d in domains]+[a['rect'] for a in auxiliary])
    label_conflicts,label_clearance,label_rects=overview_label_geometry(domains,auxiliary,plates)
    no=0
    # Within each chapter nodes occupy constant non-overlapping grid cells; cross chapter plates audited.
    for p in plates:
        ns=nodes[p['start']:p['start']+p['count']]
        for i,a in enumerate(ns):
            for b in ns[:i]:
                if (a[1]-b[1])**2+(a[2]-b[2])**2<(a[3]+b[3])**2:no+=1
    audit={'domains':len(domains),'digraphDomains':len(domains),'supplementalTerritories':len(auxiliary),'numberedChapters':sum(0<=p['n']<95 for p in plates),'chapters':sum(0<=p['n']<95 for p in plates),'modules':len(plates),'statementNodes':len(nodes),'contextEndpoints':len(ctxpoints),'externalNodes':len(external),'chapterPlateOverlaps':len(po),'domainCorridorConflicts':len(do),'territoryOverlaps':len(ao),'territoryLabelOverlaps':len(label_conflicts),'territoryLabelAuditViewport':list(LABEL_VIEWPORT),'territoryLabelBoundingRects':label_rects,'territoryLabelConflictPairs':label_conflicts,'bookFramingLabelClearancePx':label_clearance,'statementNodeOverlaps':no,'missingNodeIds':sorted(set(stm)-set(n[0] for n in nodes)),'bundledEdges':sum(e[6]==0 for e in packed),'overviewBundleRoutes':len(bundles),'overviewBundledExplicitMembership':sum(len(b[-1]) for b in bundles if b[0]==0),'explicitEdges':len(explicit),'vocabEdges':sum(e[6]==1 for e in packed),'externalEdgesOnShelf':sum(e[6]==2 for e in packed),'drawnShelfExternalEdges':sum(e[6]==2 for e in packed),'externalEdges':g['stats']['externalCitationEdges'],'inspectorOnlyExternalEdges':len(missing_external),'externalEdgesNotOnShelf':len(missing_external),'unplottedExternalIds':missing_external,'sourceGraphSHA256':hashlib.sha256((site/'edition/data/graph-deep.json').read_bytes()).hexdigest(),'worldBounds':[0,0,W,H]}
    layout={'worldBounds':[0,0,W,H],'domains':domains,'chapters':plates,'auxiliary':auxiliary,'nodes':nodes,'contextEndpoints':ctxpoints,'externalNodes':external,'edges':packed,'bundles':bundles,'kinds':KINDS,'relations':relations,'stats':{k:v for k,v in audit.items() if isinstance(v,int)}}
    # Report deterministic failure explicitly instead of silently moving or discarding source content.
    if po or do or ao or no or label_conflicts or min(label_clearance.values())<20 or audit['missingNodeIds'] or audit['bundledEdges']!=len(explicit):raise ValueError(f"Layout constraints fail: {audit}; chapter pairs={[(plates[i]['n'],plates[j]['n']) for i,j in po[:12]]}; domain corridor pairs={[(domains[i]['id'],domains[j]['id']) for i,j in do[:12]]}; territories={ao[:12]};")
    for p in plates:
        x,y,w,h=p['rect'];assert x>=0 and y>=0 and x+w<=W and y+h<=H,p
    out=site/'edition/data';fmt(out/'panorama-layout.json',layout);fmt(out/'panorama-audit.json',audit)
    raw=(out/'panorama-layout.json').read_bytes();(out/'panorama-layout.json.gz').write_bytes(gzip.compress(raw,mtime=0));assert audit['drawnShelfExternalEdges']+audit['inspectorOnlyExternalEdges']==audit['externalEdges'];print('PANORAMA',len(raw),'raw bytes',len(gzip.compress(raw)),'gzip bytes',json.dumps({k:v for k,v in audit.items() if not isinstance(v,list)},ensure_ascii=False))
    return audit
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--site',type=Path,default=Path(__file__).resolve().parents[1]/'site');build(p.parse_args().site)
