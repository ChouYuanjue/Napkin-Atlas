"""Production-route browser audit for V7 discovery. Creates only fresh ephemeral browser profiles.
Run with a candidate base URL and an evidence directory; all evidence is marked draft or frozen.
"""
import argparse,hashlib,json,os,re,time,traceback,urllib.parse
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

parser=argparse.ArgumentParser()
parser.add_argument('--base',default='http://127.0.0.1:18677')
parser.add_argument('--out',type=Path,default=Path(r'E:\.project\NapkinSourceBrief\v7-discovery-draft'))
parser.add_argument('--frozen',action='store_true')
parser.add_argument('--only',nargs='*')
args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
BASE=args.base.rstrip('/')
QUERIES={'Minkowski':'minkowski-mousetrap-classgrp','Goodstein':'goodstein-ordinal-stepper','Ch.56':'minkowski-mousetrap-classgrp','Yoneda':'naturality-yoneda-lab'}
report={'base':BASE,'frozen':args.frozen,'started':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'checks':[]}

def go(pg,path):
    pg.goto(BASE+path,wait_until='domcontentloaded')
    pg.wait_for_function('window.napkinReady===true',timeout=30000)
def snap(pg,name):
    name=name+'.png'
    pg.screenshot(path=str(args.out/name),animations='disabled')
    return name
def links(loc):
    return loc.evaluate_all("xs=>xs.map(a=>a.getAttribute('href')).filter(Boolean)")
def assert_visible(l):expect(l).to_be_visible(timeout=10000)
def eq(a,b,label=''):
    assert a==b,(label,a,b)
def path(pg):return urllib.parse.urlparse(pg.url).path.rstrip('/')
def choose_result(pg,slug):
    return pg.locator('.lab-card a.lab-go[href="/labs/'+slug+'"]')
def boardItems(pg):
    return pg.evaluate("""async()=>{const db=(await import('/edition/storage.js')).db;return (await db.all('napkinBoards')).flatMap(b=>b.items||[])}""")
def wait_board(pg,slug):
    deadline=time.monotonic()+10
    while time.monotonic()<deadline:
        if any(i.get('labId')==slug and i.get('kind')=='lab_widget' for i in boardItems(pg)):return
        pg.wait_for_timeout(80)
    raise AssertionError(('actual persisted board item missing',slug,boardItems(pg)))
def registry(pg):return pg.evaluate("async()=> (await import('/edition/labs/registry.js')).labs")
def urlset(ls):return sorted('/labs/'+l['id'] for l in ls)
def heading_card_map(pg,ls,n):
    return pg.evaluate("""({labs,n})=>labs.map(l=>{const e=document.getElementById('lab-'+l.id),head=l.sectionMap[n]?.anchor||l.sectionAnchor||'',target=document.getElementById(head);let prev=e?.previousElementSibling;while(prev&&prev.tagName!=='H2')prev=prev.previousElementSibling;let next=e?.nextElementSibling;while(next&&next.tagName!=='H2')next=next.nextElementSibling;return {lab:l.id,expected:head,previous:prev?.id||'',next:next?.id||'',headExists:!!target,offset:e?.getBoundingClientRect().top||0}})""",{'labs':ls,'n':str(n)})
def gallery(pg,r):
    go(pg,'/labs');assert_visible(pg.locator('.lab-card').first);eq(pg.locator('.lab-card').count(),len(r),'registry/gallery count')
    inp=pg.get_by_role('searchbox',name='Filter labs by chapter, topic or theorem')
    matches={}
    for q,l in QUERIES.items():
        inp.fill(q)
        assert_visible(choose_result(pg,l))
        matches[q]=links(pg.locator('.lab-card a.lab-go'))
        snap(pg,'gallery-'+re.sub(r'[^a-zA-Z0-9]','',q))
    inp.fill('')
    domain_counts={}
    for group in sorted(set(l['domainGroup'] for l in r)):
        chip=pg.locator('[data-group='+json.dumps(group)+']')
        assert_visible(chip);size=len([l for l in r if l['domainGroup']==group])
        count=re.search(r'\((\d+)\)$',chip.inner_text())
        eq(int(count[1]) if count else None,size,group+' chip')
        chip.click();eq(sorted(links(pg.locator('.lab-card a.lab-go'))),urlset([l for l in r if l['domainGroup']==group]),group+' filter list')
        domain_counts[group]=size
    pg.locator('[data-group="All"]').click()
    parts=pg.locator('.lab-part');first=parts.first;summary=first.locator('summary').inner_text();first.locator('summary').click();eq(first.get_attribute('open'),None,'closed part');pg.wait_for_timeout(100)
    assert not first.locator('.lab-card').first.is_visible()
    inp.fill('Goodstein');assert_visible(choose_result(pg,QUERIES['Goodstein']))
    inp.fill('');eq(first.get_attribute('open'),None,'part remains closed after filtering')
    first.locator('summary').click();assert_visible(first.locator('.lab-card').first)
    # Generate genuine saved state through a control (not by writing the database).
    slug='outer-measure-cover'
    go(pg,'/labs/'+slug);assert_visible(pg.locator('.lab-interactive input[type=range]').first)
    pg.locator('.lab-interactive input[type=range]').first.focus();pg.keyboard.press('ArrowRight')
    deadline=time.monotonic()+10
    while time.monotonic()<deadline and not pg.evaluate("async()=>!!await (await import('/edition/storage.js')).db.get('settings','lab:outer-measure-cover')"):pg.wait_for_timeout(80)
    assert pg.evaluate("async()=>!!await (await import('/edition/storage.js')).db.get('settings','lab:outer-measure-cover')")
    idx=[l['id'] for l in r].index(slug)
    nav=pg.locator('.lab-next-prev a');eq(links(nav),['/labs/'+r[idx-1]['id'],'/labs/'+r[idx+1]['id']],'previous/next source registry')
    snap(pg,'gallery-prev-next');nav.last.click();pg.wait_for_url('**/labs/'+r[idx+1]['id']);pg.locator('.lab-next-prev a').first.click();pg.wait_for_url('**/labs/'+slug)
    go(pg,'/labs');saved=pg.locator('[data-group="Saved"]');assert_visible(saved);saved.click();eq(links(pg.locator('.lab-card a.lab-go')),['/labs/'+slug]);assert_visible(pg.locator('.lab-saved'));snap(pg,'gallery-saved')
    inp.fill('Goodstein');assert_visible(pg.get_by_text('No experiments match these filters.',exact=True));inp.fill('');return {'total':len(r),'matches':matches,'collapsedPart':summary,'saved':[slug],'domainCounts':domain_counts,'prevNext':[r[idx-1]['id'],r[idx+1]['id']]}
def reader(pg,r):
    results=[]
    for w in [1280,375]:
      pg.set_viewport_size({'width':w,'height':900 if w==1280 else 812})
      for n in [7,14,90]:
        ls=[l for l in r if n in l['chapters']]
        assert len(ls)>=2
        slug=next(l['moduleId'] for l in ls if l['chapters'][0]==n)
        go(pg,'/read/'+slug)
        pg.wait_for_selector('.nr-lab-embed')
        eq(pg.locator('.nr-lab-embed').count(),len(ls),'chapter count')
        anchors=heading_card_map(pg,ls,n)
        for a in anchors:
            assert a['headExists'],(n,a)
            eq(a['previous'],a['expected'],'inline placement '+a['lab'])
        glance=pg.get_by_role('button',name='Go to the inline laboratories')
        assert str(len(ls)) in glance.inner_text()
        glance.click();outline=pg.locator('.nr-outline-labs');assert_visible(outline);eq(outline.locator('button').count(),len(ls))
        snap(pg,'reader-ch'+str(n)+'-multi-outline-'+str(w))
        for lab in ls:
            if not outline.is_visible():glance.click()
            outline.locator('button').filter(has_text=lab['title']).click()
            card=pg.locator('#lab-'+lab['id']);card.scroll_into_view_if_needed()
            assert card.is_visible();snap(pg,'reader-ch'+str(n)+'-'+lab['id']+'-'+str(w))
        assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth'),(w,n,'document overflow')
        results.append({'viewport':w,'chapter':n,'slug':slug,'anchors':anchors})
    return results
def map_geometry(pg):
    return pg.locator('.at-overview').evaluate_all("""els=>els.map(e=>{
    const box=e.getBoundingClientRect(),range=e.querySelector('.at-range'),title=e.querySelector('strong');
    function textrects(n){if(!n)return[];const r=document.createRange();r.selectNodeContents(n);return Array.from(r.getClientRects()).map(x=>({x:x.x,y:x.y,w:x.width,h:x.height,r:x.right,b:x.bottom})).filter(x=>x.w>0&&x.h>0)}
    let a=textrects(title),b=textrects(range);const small=.5;let overflow=[...a,...b].filter(x=>x.x<box.left-small||x.r>box.right+small||x.y<box.top-small||x.b>box.bottom+small);let clashes=[];for(let u of a)for(let v of b)if(Math.min(u.r,v.r)-Math.max(u.x,v.x)>small&&Math.min(u.b,v.b)-Math.max(u.y,v.y)>small)clashes.push([u,v]);
    return{id:e.dataset.node,text:range?.textContent||'',rect:[box.x,box.y,box.width,box.height],overflow,clashes,title:a,range:b}
    })""")
def map_audit(pg,r):
    graph=pg.evaluate("async()=>await (await fetch('/edition/atlas/graph.json')).json()")
    expected={x['id']:len([l for l in r if set(x['chapters'])&set(l['chapters'])]) for x in graph['nodes']}
    views=[]
    for w in [1440,1280,820]:
        pg.set_viewport_size({'width':w,'height':900})
        go(pg,'/?view=atlas');pg.wait_for_selector('.at-overview')
        pg.wait_for_timeout(250);g=map_geometry(pg)
        eq(len(g),len(expected),'domain count')
        for x in g:
            match=re.search(r'⚡\s*(\d+)',x['text'])
            eq(int(match[1]) if match else 0,expected[x['id']],x['id'])
        failures=[{'id':x['id'],'overflow':x['overflow'],'clashes':x['clashes']} for x in g if x['overflow'] or x['clashes']]
        snap(pg,'topic-map-'+str(w))
        views.append({'width':w,'domains':g,'collisionFailures':failures})
    report['mapGeometryDraft']=views
    # Exercise actual UI inspector, expand and pin. Use domain with 5+ labs.
    pg.set_viewport_size({'width':1280,'height':900});go(pg,'/?view=atlas');pg.wait_for_selector('.at-overview')
    domain=next(x for x in graph['nodes'] if x['id']=='topology')
    ls=[l for l in r if set(domain['chapters'])&set(l['chapters'])]
    pg.locator('[data-node="topology"]').first.click();ins=pg.locator('.at-domain-labs');assert_visible(ins)
    eq(ins.locator(':scope > summary').inner_text(),'Labs ('+str(len(ls))+')')
    eq(ins.locator('.at-domain-lab:visible').count(),min(4,len(ls)), 'preview list')
    if len(ls)>4:ins.locator('details summary').click()
    eq(links(ins.locator('.at-domain-lab a')),['/labs/'+l['id'] for l in ls])
    snap(pg,'topic-map-domain-inspector')
    pin_id=ls[0]['id'];ins.locator('button[data-action="pin-lab:'+pin_id+'"]').click();wait_board(pg,pin_id)
    toast=pg.get_by_role('link',name='View →')
    if toast.is_visible():toast.click()
    else:go(pg,'/?view=atlas')
    # Ensure the actual stored item renders in the active board.
    live=pg.locator('.at-live-lab [data-lab="'+pin_id+'"]')
    assert_visible(live)
    snap(pg,'topic-map-pinned-actual-board'); print('After pin focus:',[(i.get('labId'),i.get('kind')) for i in boardItems(pg)],flush=True)
    # Start on default board again to use the picker with its full groups.
    go(pg,'/?view=atlas');print('After navigating back:',[(i.get('labId'),i.get('kind')) for i in boardItems(pg)],flush=True);picker=pg.get_by_role('button',name='Drop Math Lab',exact=True)
    if not picker.is_visible():
        done=pg.get_by_role('button',name='Done',exact=True)
        if done.is_visible():done.click()
    assert_visible(picker);picker.click()
    search=pg.get_by_role('searchbox',name='Search math labs');assert_visible(search)
    expected_groups=sorted(set(l['domainGroup'] for l in r))
    eq(sorted(pg.locator('.at-lab-domain h4').all_text_contents()),expected_groups,'picker groups')
    search.fill('Goodstein')
    target='goodstein-ordinal-stepper'
    eq(pg.locator('.at-lab-domain:visible').count(),1)
    eq(pg.locator('.at-picker [data-lab-id]:visible').count(),1)
    pg.keyboard.press('ArrowDown');eq(pg.evaluate('document.activeElement.dataset.labId'),target,'keyboard focus')
    snap(pg,'drop-math-lab-keyboard')
    pg.keyboard.press('Enter');wait_board(pg,target);assert_visible(pg.locator('.at-live-lab [data-lab="'+target+'"]'))
    snap(pg,'drop-math-lab-board');print('After drop:',[(i.get('labId'),i.get('kind')) for i in boardItems(pg)],flush=True)
    persisted=[i.get('labId') for i in boardItems(pg) if i.get('kind')=='lab_widget']
    assert pin_id in persisted and target in persisted, ('pin/drop coexisting', pin_id, target, persisted)
    pg.reload();pg.wait_for_function('window.napkinReady===true',timeout=30000);wait_board(pg,target)
    return {'counts':expected,'viewports':views,'domain':{'id':'topology','labs':urlset(ls),'pinned':pin_id},'keyboardDropped':target,'storedBoardLabIds':persisted,'collisionFailures':sum(len(v['collisionFailures']) for v in views)}
def web(pg,r):
    results=[]
    for w in [1280,375]:
        pg.set_viewport_size({'width':w,'height':900 if w==1280 else 812})
        go(pg,'/?lens=web&seed=ch-7-stmt-0')
        pg.wait_for_selector('.dw-card:visible')
        card=pg.locator('.dw-card[data-id="ch-7-stmt-0"]:visible')
        assert_visible(card)
        related=card.locator('footer > button[data-act^="chapter-labs:"]')
        assert_visible(related)
        eq(card.locator('footer > button[data-act^="lab:"]').count(),0,'one entrance when many')
        ls=[l for l in r if 7 in l['chapters']]
        eq(related.inner_text(),'⚡ Labs ('+str(len(ls))+')')
        snap(pg,'theorem-web-related-trigger-'+str(w))
        related.click();box=pg.locator('.dw-chapter-labs');assert_visible(box)
        assert_visible(pg.get_by_role('heading',name='Chapter Labs',exact=True))
        eq(sorted(links(box.locator('a[href^="/labs/"]'))),urlset(ls),'Web full-page alternatives')
        eq(box.locator('strong').all_text_contents(),[l['title'] for l in ls])
        eq(box.locator('small').all_text_contents(),[l['bookRef'] for l in ls])
        snap(pg,'theorem-web-chapter-labs-modal-'+str(w))
        # Non-first selection proves the modal spawns the chosen lab instead of defaulting to first.
        target=next(l for l in ls if l['id']=='punctured-path-homotopy')
        box.get_by_role('button',name='Open '+target['title']+' here').click()
        live=pg.locator('.dw-live:visible').filter(has=pg.locator('[data-lab="'+target['id']+'"]'))
        assert_visible(live);assert_visible(live.locator('.lab-interactive :is(input,button,select)').first)
        direct=live.get_by_role('link',name='Open full lab page')
        eq(direct.get_attribute('href'),'/labs/'+target['id'])
        snap(pg,'theorem-web-selected-live-'+str(w))
        direct.click();pg.wait_for_url('**/labs/'+target['id']);assert_visible(pg.locator('.lab-interactive'))
        # Click the modal's other Full Page alternative.
        go(pg,'/?lens=web&seed=ch-7-stmt-0')
        pg.locator('.dw-card[data-id="ch-7-stmt-0"]:visible [data-act^="chapter-labs:"]').click()
        pg.locator('.dw-chapter-labs a[href="/labs/finite-topology-axioms"]').click()
        pg.wait_for_url('**/labs/finite-topology-axioms');assert_visible(pg.locator('.lab-interactive'))
        # A single-lab chapter bypasses the modal and opens live directly.
        go(pg,'/?lens=web&seed=ch-36-stmt-0')
        solo=pg.locator('.dw-card[data-id="ch-36-stmt-0"]:visible')
        assert_visible(solo);eq(solo.locator('footer > button[data-act^="chapter-labs:"]').count(),0)
        openlab=solo.locator('footer > button[data-act^="lab:"]');eq(openlab.inner_text(),'⚡ Open Lab')
        openlab.click();s_live=pg.locator('.dw-live:visible').filter(has=pg.locator('[data-lab="outer-measure-cover"]'))
        assert_visible(s_live);assert_visible(s_live.locator('.lab-interactive :is(input,button,select)').first)
        assert not pg.locator('#edition-dialog').is_visible()
        snap(pg,'theorem-web-single-live-'+str(w))
        eq(s_live.get_by_role('link',name='Open full lab page').get_attribute('href'),'/labs/outer-measure-cover')
        results.append({'viewport':w,'multiRoutes':urlset(ls),'chosenLive':target['id'],'fullPageAlternatives':True,'singleLive':'outer-measure-cover'})
    return results
def panorama(pg,r):
    go(pg,'/?view=atlas');assert pg.locator('.np-stage').count()==0
    switch=pg.get_by_role('link',name='Full Napkin');assert_visible(switch);switch.click()
    pg.wait_for_selector('.np-stage');eq(path(pg),'/panorama');assert_visible(pg.locator('.np-sheet'));snap(pg,'full-napkin-opt-in')
    expected=urlset([l for l in r if 7 in l['chapters']])
    directory=pg.locator('[data-pan="directory"]').first
    if directory.count():
        directory.click();box=pg.locator('.np-directory');assert_visible(box)
        plate=box.locator('[data-pan="dirinspect:plate:7"]');plate.click()
    else:
        pg.locator('.np-search input').fill('chapter 7')
        pg.locator('.np-results button').filter(has_text=re.compile('Topological Spaces',re.I)).first.click()
    ins=pg.locator('.np-inspector');related=ins.locator('.related-labs');assert_visible(related);a=sorted(links(related.locator('a[href^="/labs/"]')));eq(a,expected,'Panorama chapter links');snap(pg,'full-napkin-chapter-related')
    stmt=ins.locator('[data-pan="inspect:ch-7-stmt-0"]')
    if not stmt.count():stmt=ins.locator('[data-pan^="inspect:"]').first
    assert_visible(stmt);statement=stmt.inner_text();stmt.click();assert_visible(related);b=sorted(links(related.locator('a[href^="/labs/"]')));eq(b,expected,'Panorama statement links');snap(pg,'full-napkin-statement-related')
    related.locator('a[href="/labs/finite-topology-axioms"]').click();pg.wait_for_url('**/labs/finite-topology-axioms')
    return {'optIn':True,'chapter':7,'chapterLinks':a,'statement':statement,'statementLinks':b}
def global_search(pg,r):
    go(pg,'/labs');pg.keyboard.press('Control+k')
    box=pg.get_by_role('searchbox',name='Search the book')
    assert_visible(box);labs=pg.get_by_role('button',name='Labs',exact=True);assert_visible(labs);labs.click()
    evidence={}
    for q,id in QUERIES.items():
        box.fill(q);hit=pg.locator('.palette-list a[href="/labs/'+id+'"]');assert_visible(hit)
        evidence[q]=links(pg.locator('.palette-list a[href^="/labs/"]'));snap(pg,'global-search-'+re.sub(r'[^a-zA-Z0-9]','',q))
    box.fill('Yoneda');pg.locator('.palette-list a[href="/labs/naturality-yoneda-lab"]').click();pg.wait_for_url('**/labs/naturality-yoneda-lab')
    return evidence
def fingerprint(req):
    paths=['/edition/labs/registry.js','/edition/labs.js','/edition/reader.js','/edition/atlas.js','/edition/deep-web.js','/edition/panorama.js','/edition/tools.js','/edition/labs.css','/edition/data/pipeline-manifest.json']
    out={}
    for p in paths:
        r=req.get(BASE+p)
        out[p]={'status':r.status,'sha256':hashlib.sha256(r.body()).hexdigest()}
    return out
def main():
    exe=os.environ.get('CHROMIUM_PATH')
    with sync_playwright() as pw:
        br=pw.chromium.launch(headless=True,executable_path=exe or pw.chromium.executable_path)
        req=pw.request.new_context();before=fingerprint(req);report['candidateAssets']=before
        for name,fn in [('gallery',gallery),('reader',reader),('topicMap',map_audit),('web',web),('panorama',panorama),('globalSearch',global_search)]:
            if args.only and name not in args.only:continue
            cx=br.new_context(viewport={'width':1280,'height':900},device_scale_factor=1,reduced_motion='reduce',service_workers='block')
            pg=cx.new_page();pg.set_default_timeout(10000);errors=[];outside=[]
            pg.on('pageerror',lambda e:errors.append(str(e)))
            pg.on('request',lambda q:outside.append(q.url) if q.url.startswith('http') and not q.url.startswith(BASE+'/') else None)
            rec={'name':name}
            try:
                go(pg,'/labs');r=registry(pg);report['registryCount']=len(r)
                info=fn(pg,r);rec['result']=info;rec['status']='pass'
                if name=='topicMap' and info.get('collisionFailures'):rec['status']='fail'
            except Exception as e:
                rec.update(status='fail',failure=str(e),traceback=traceback.format_exc());rec['failureScreenshot']=snap(pg,name+'-failure')
            rec.update(jsErrors=errors,externalRequests=outside)
            if errors or outside:rec['status']='fail'
            report['checks'].append(rec);print(name,rec['status'],str(rec.get('failure',''))[:220],flush=True)
            cx.close()
        report['candidateAssetsStable']=before==fingerprint(req);req.dispose();br.close()
    report['finished']=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())
    report['status']='pass' if all(c['status']=='pass' for c in report['checks']) and (not args.frozen or report['candidateAssetsStable']) else 'fail'
    (args.out/'v7-discovery-audit.json').write_text(json.dumps(report,indent=2,ensure_ascii=False,default=str),encoding='utf8')
    print(report['status'],len(report['checks']),'suites; evidence',str(args.out),flush=True)
    return int(report['status']!='pass')
if __name__=='__main__':raise SystemExit(main())
