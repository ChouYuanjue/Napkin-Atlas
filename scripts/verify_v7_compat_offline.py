"""V7 gate: real V6-built state, in-place browser upgrade, transferable backup, cold offline.
Only isolated Chromium contexts and explicitly named localhost servers; no user profile is accessed.
"""
from pathlib import Path
from urllib.parse import urlsplit, urlencode
from http.server import ThreadingHTTPServer
import argparse, base64, functools, hashlib, importlib.util, json, os, re, sys, threading, time
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
LEGACY = ('dihedral-cayley','metric-balls','quotient-normal','linear-map-2d','discrete-fourier','orbit-stabilizer','quantum-circuit','epsilon-delta','complex-contour','covering-helix','commutative-chaser','spec-explorer')
STORES = ('progress','problemStates','annotations','chapterScratchpads','napkinBoards','reviewDeck','settings','statementMastery','externalBookmarks','jumpTrails')
# Only synthetic, local-only examples of the real V6 record schema; Lab controls/pins come from V6 UI below.
FIXTURES = {
 'progress': ('compat-fixture-progress',dict(chapterId='1',seen=['sec:group_defn'],mastered=False,updatedAt=1)),
 'problemStates': ('compat-fixture-problem',dict(problemId='compat-fixture-problem',chapterId='1',status='attempted',scratchMarkdown='Synthetic solution draft',inkStrokes=[],updatedAt=1)),
 'annotations': ('compat-fixture-ann',dict(id='compat-fixture-ann',chapterId='1',blockId='compat-placeholder',kind='note',color='blue',textQuote='Synthetic quote',noteMarkdown='Synthetic annotation',createdAt=1,updatedAt=1)),
 'chapterScratchpads': ('compat-fixture-pad',dict(chapterId='1',markdown='Synthetic scratchpad',inkStrokes=[dict(points=[dict(x=1,y=2),dict(x=3,y=4)],tool='pen')],updatedAt=1)),
 'reviewDeck': ('compat-fixture-review',dict(id='compat-fixture-review',refId='compat-placeholder',chapterId='1',nextReviewAt='2026-12-26T00:00:00Z',intervalDays=1,easeFactor=2.5,repetitions=1)),
 'settings': ('compat-fixture-setting',dict(token='synthetic user preference',nested=[1,2,3])),
 'statementMastery': ('compat-fixture-statement',dict(statementId='compat-fixture-statement',status='learning',updatedAt=1)),
 'externalBookmarks': ('bookmark:compat-fixture',dict(id='bookmark:compat-fixture',url='https://example.invalid/math',title='Synthetic local bookmark',kind='article',linkedNodeIds=[],noteMarkdown='Synthetic bookmark note',createdAt=1)),
 'jumpTrails': ('compat-fixture-trail',dict(id='compat-fixture-trail',steps=[dict(chapterId='1',anchor='compat-placeholder')],updatedAt=1))
}
NOTEBOOK=json.dumps({'notes':{'15:2':'Synthetic V1 notebook retained'},'bookmarks':[]},separators=(',',':'))
spec=importlib.util.spec_from_file_location('napkin_serve', ROOT/'serve.py')
serve=importlib.util.module_from_spec(spec);spec.loader.exec_module(serve)
class BurstServer(ThreadingHTTPServer):
    request_queue_size=128
class Quiet(serve.Handler):
    def log_message(self,*a):pass
    def copyfile(self,src,dst):
        try:super().copyfile(src,dst)
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
class Switching(Quiet):
    def __init__(self,*a,**kw):super().__init__(*a,directory=str(self.server_root()),**kw)
    @staticmethod
    def server_root():return Switching.root
def module(ver):return '/edition/storage.js?v=neon-v'+str(ver)+'-1'
def poll(page,fn,description,timeout=15):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        v=fn()
        if v:return v
        page.wait_for_timeout(50)
    raise AssertionError(description)
def go(page,base,route):
    r=page.goto(base+route,wait_until='domcontentloaded',timeout=60000)
    assert r is not None and r.status==200,(route,r.status if r else None)
    page.wait_for_function('window.napkinReady===true',timeout=25000)
def spa(page,route,selector):
    # Drive the app's actual popstate handler; avoid repeated full HTML fetches from the slow Windows fixture.
    old=page.locator(selector).count()
    if old:
        page.locator(selector).first.wait_for(state='attached')
    page.evaluate("route=>{history.pushState(null,'',route);dispatchEvent(new PopStateEvent('popstate'))}",route)
    page.locator(selector).first.wait_for(state='attached',timeout=25000)
def db(page,ver,code,arg=None):
    return page.evaluate('async arg=>{const {db,stores,exportData,importData}=await import('+json.dumps(module(ver))+');'+code+'}',arg)
def controls(host):
    return host.locator('input,select,button[aria-pressed]').evaluate_all("els=>els.map(x=>[x.tagName,x.getAttribute('aria-label')||'',x.type||'',x.type==='checkbox'||x.type==='radio'?x.checked:x.tagName==='BUTTON'?x.getAttribute('aria-pressed'):x.value])")
def ready(host):host.locator('button,select,input').first.wait_for(state='attached')
def perturb(p,host,slug):
    if slug=='discrete-fourier':
        host.get_by_role('button',name='Toggle harmonic 1',exact=True).click();return
    slider=host.locator('input[type=range]:not([disabled])')
    sel=host.locator('select:not([disabled])')
    if slider.count():
        s=slider.first;s.scroll_into_view_if_needed();s.focus()
        s.press('ArrowLeft' if s.evaluate('x=>+x.value>=+x.max') else 'ArrowRight')
    elif sel.count() and sel.first.locator('option').count()>1:
        s=sel.first;s.select_option(index=(s.evaluate('x=>x.selectedIndex')+1)%s.locator('option').count())
    else:host.locator('button:not([disabled])').first.click()
def cache_urls(p):
    return p.evaluate("""async()=>Object.fromEntries(await Promise.all((await caches.keys()).map(async k=>[k,(await(await caches.open(k)).keys()).map(r=>new URL(r.url).pathname+new URL(r.url).search)])))""")
def activate(p,ver):
    p.evaluate("async()=>{await navigator.serviceWorker.ready;await (await navigator.serviceWorker.getRegistration()).update()}")
    # V7 hotfix and subsequent builds use a content-addressed worker.
    release=re.search(r'/edition-release/([a-f0-9]{24})/',p.content()) if ver==7 else None
    key='napkin-release-shell-'+release[1] if release else f'napkin-shell-canvas-{ver}'
    worker='/sw-'+release[1]+'.js' if release else '/sw.js'
    p.wait_for_function("([key,worker])=>caches.keys().then(k=>k.includes(key) && navigator.serviceWorker.controller?.scriptURL.endsWith(worker))",arg=[key,worker],timeout=30000)
    # A controller may claim the page immediately after cache creation, so also poll registration state.
    p.wait_for_function("navigator.serviceWorker.getRegistration().then(r=>!r.installing&&!r.waiting&&r.active?.state==='activated')",timeout=30000)
def settings(p):
    p.locator('#tools-open').click()
    p.get_by_role('tab',name='Backup & Offline').click()
def export_ui(p,path):
    with p.expect_download() as dl:p.get_by_role('button',name='Export workspace (.napkin.json)',exact=True).click()
    dl.value.save_as(str(path))
    return json.loads(path.read_text(encoding='utf-8'))
def flatten_pins(boards):
    return {it['id']:it for b in boards for it in b['items'] if it.get('kind')=='lab_widget'}
def part_values(payload):return {s:dict(payload['data'][s]) for s in STORES}
def ensure_saved(p,ver,expected):
    for s,v in expected.items():
        key,val=v
        assert db(p,ver,'return await db.get(arg[0],arg[1])',[s,key])==val,s
    assert p.evaluate("localStorage.getItem('napkin-atlas-notebook-v1')")==NOTEBOOK
def upgrade(browser,v6,v7,out,events,seed=None):
    Switching.root=v6
    server=BurstServer(('127.0.0.1',0),Switching)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    base=f'http://127.0.0.1:{server.server_port}'
    ctx=browser.new_context(viewport={'width':1280,'height':800},accept_downloads=True)
    p=observed_page(ctx,base,events,'upgrade')
    saved={};old_page_controls={};old_pin_controls={};pin_ids={}
    go(p,base,'/labs')
    assert p.locator('.lab-card').count()==12
    activate(p,6)
    if seed:
        # A genuine V6 UI export from an earlier test pass; do not manufacture lab states or old pins.
        payload=json.loads(seed.read_text(encoding='utf-8'));settings(p)
        p.locator('input[type=file]').set_input_files(str(seed))
        poll(p,lambda:db(p,6,"return await db.get('settings','compat-fixture-setting')"),'V6 fixture import did not load')
        go(p,base,'/labs')
        for slug in LEGACY:
            saved[slug]=dict(payload['data']['settings'])['lab:'+slug]
            item=next(it for it in flatten_pins(list(dict(payload['data']['napkinBoards']).values())).values() if it['labId']==slug)
            pin_ids[slug]=item['id']
            spa(p,'/labs/'+slug,'.lab-interactive[data-lab="'+slug+'"]')
            host=p.locator('.lab-interactive[data-lab="'+slug+'"]');ready(host);old_page_controls[slug]=controls(host)
    else:
        for slug in LEGACY:
            spa(p,'/labs/'+slug,'.lab-interactive[data-lab="'+slug+'"]')
            host=p.locator('.lab-interactive[data-lab="'+slug+'"]');ready(host)
            before=db(p,6,"return await db.get('settings','lab:'+arg)",slug)
            perturb(p,host,slug)
            value=poll(p,lambda: (lambda x:x if x and x!=before else None)(db(p,6,"return await db.get('settings','lab:'+arg)",slug)),slug+' V6 actual control did not save')
            saved[slug]=value;old_page_controls[slug]=controls(host)
            pin=p.get_by_role('button',name='Pin lab to my Napkin',exact=True);pin.click()
            item=poll(p,lambda:next((it for it in flatten_pins(db(p,6,"return await db.all('napkinBoards')")).values() if it['labId']==slug and it['state']==value),None),'V6 exact pin '+slug)
            pin_ids[slug]=item['id']
            if slug=='discrete-fourier':
                # V6 live animation snapshot contract, tested independently of old stored phase.
                host.get_by_role('button',name='Play phasors').click()
                phase=host.get_by_label('Phase',exact=True)
                seen=poll(p,lambda:float(phase.input_value()) if float(phase.input_value())>.03 else None,'V6 phasor phase never advanced')
                pin.click()
                anim=poll(p,lambda:next((it for it in flatten_pins(db(p,6,"return await db.all('napkinBoards')")).values() if it['labId']==slug and it['id']!=pin_ids[slug]),None),'V6 animated pin')
                assert abs(anim['state']['phase']-seen)<.2
                host.get_by_role('button',name='Pause phasors').click()
            print('V6 saved and pinned',slug,flush=True)
    def pin_host(slug,ver):
        q=urlencode({'view':'atlas','board':'atlas-overlay','pin':pin_ids[slug]})
        spa(p,'/?'+q,'[data-item="'+pin_ids[slug]+'"] .lab-interactive')
        host=p.locator('[data-item="'+pin_ids[slug]+'"] .lab-interactive')
        ready(host)
        return host
    # Record the V6 board ABI itself rather than assume page mode and board mode have identical controls.
    for slug in LEGACY:
        host=pin_host(slug,6)
        old_pin_controls[slug]=controls(host)
    # The pause action may legitimately change the Fourier page state after the earlier ordinary pin.
    spa(p,'/labs/discrete-fourier','.lab-interactive[data-lab="discrete-fourier"]')
    h=p.locator('.lab-interactive[data-lab="discrete-fourier"]');ready(h)
    saved['discrete-fourier']=db(p,6,"return await db.get('settings','lab:discrete-fourier')")
    old_page_controls['discrete-fourier']=controls(h)
    # All ten stores must contain actual shape-compatible portable data in V6.
    db(p,6,'for(const [s,[k,v]] of Object.entries(arg))await db.set(s,k,v);return await Promise.all(stores.map(async s=>[s,(await db.keys(s)).length]))',FIXTURES)
    p.evaluate("v=>localStorage.setItem('napkin-atlas-notebook-v1',v)",NOTEBOOK)
    settings(p);old_backup=export_ui(p,out/'v7-v6-fixture-backup.napkin.json')
    old=part_values(old_backup);assert set(old)==set(STORES) and all(old[s] for s in STORES)
    p.screenshot(path=out/'v7-v6-backup-before-upgrade.png')
    (out/'v7-v6-executed-controls.json').write_text(json.dumps({'states':saved,'page':old_page_controls,'board':old_pin_controls,'pinIds':pin_ids},ensure_ascii=False),encoding='utf-8')
    # Same HTTP origin, same browser profile, old SW caches retained; only server root switches.
    Switching.root=v7
    go(p,base,'/labs')
    p.wait_for_function("document.querySelectorAll('.lab-card').length===103",timeout=20000)
    activate(p,7)
    ensure_saved(p,7,FIXTURES)
    exact={};for_later={}
    for slug in LEGACY:
        spa(p,'/labs/'+slug,'.lab-interactive[data-lab="'+slug+'"]')
        host=p.locator('.lab-interactive[data-lab="'+slug+'"]');ready(host)
        now=db(p,7,"return await db.get('settings','lab:'+arg)",slug)
        assert now==saved[slug],(slug,now,saved[slug])
        assert controls(host)==old_page_controls[slug],(slug,'V7 page did not restore V6 controls',controls(host),old_page_controls[slug])
        host=pin_host(slug,7)
        assert controls(host)==old_pin_controls[slug],(slug,'V7 pinned controls differ',controls(host),old_pin_controls[slug])
        pin=flatten_pins(db(p,7,"return await db.all('napkinBoards')"))[pin_ids[slug]]
        # Exercise native disposal/snapshot separately without mutating the actual migrated data.
        native=host.evaluate("""async(host,slug)=>{const m=await import('/edition/labs/'+slug+'.js');let t=document.createElement('div');host.append(t);const dispose=m.default(t,{initialState:null,mode:'page'});let state=dispose?.snapshot?.();dispose?.();t.remove();return state}""",slug)
        assert native is not None,(slug,'missing native snapshot')
        assert pin['state']==old['napkinBoards']['atlas-overlay']['items'][next(i for i,it in enumerate(old['napkinBoards']['atlas-overlay']['items']) if it['id']==pin_ids[slug])]['state'],slug
        exact[slug]={'state':now,'pinId':pin['id'],'pinState':pin['state'],'pageControlsExact':True,'boardControlsExact':True}
        if slug in ('dihedral-cayley','discrete-fourier','spec-explorer'):p.screenshot(path=out/f'v7-upgraded-old-pin-{slug}.png')
        print('V7 old page and pinned controls exact',slug,flush=True)
    spa(p,'/labs','.lab-card');settings(p)
    new_backup=export_ui(p,out/'v7-upgraded-backup.napkin.json')
    before_new=part_values(new_backup)
    ensure_saved(p,7,FIXTURES)
    # User-facing import picker on a completely new browser context; compare the exported records exactly.
    ctx2=browser.new_context(viewport={'width':1280,'height':800},accept_downloads=True)
    q=observed_page(ctx2,base,events,'backup-import')
    go(q,base,'/labs');settings(q)
    q.get_by_role('combobox',name='Import mode').select_option('replace')
    q.once('dialog',lambda d:d.accept())
    q.locator('input[type=file]').set_input_files(str(out/'v7-upgraded-backup.napkin.json'))
    q.wait_for_function("window.napkinReady===true && !document.querySelector('dialog[open]')",timeout=45000)
    poll(q,lambda:db(q,7,"return await db.get('settings','compat-fixture-setting')"),'import never became visible')
    q.locator('.lab-card').first.wait_for(state='attached')
    settings(q)
    roundtrip=export_ui(q,out/'v7-backup-roundtrip.napkin.json')
    actual=part_values(roundtrip)
    differences={s:{'missing':sorted(set(before_new[s])-set(actual[s])),'unequal':sorted(k for k in before_new[s] if k in actual[s] and before_new[s][k]!=actual[s][k])} for s in STORES}
    assert all(not x['missing'] and not x['unequal'] for x in differences.values()),differences
    assert roundtrip['legacyNotebook']==NOTEBOOK
    q.screenshot(path=out/'v7-backup-roundtrip.png')
    ctx2.close();ctx.close();server.shutdown()
    return {'legacyLabs':exact,'v6BackupStoreCounts':{s:len(old[s]) for s in STORES},'v7RoundtripStoreCounts':{s:len(actual[s]) for s in STORES},'roundtripDifferences':differences,'oldPinTotal':len(flatten_pins(list(old['napkinBoards'].values()))),'v1PrintNotebookExact':True,'sameOriginUpgrade':True,'reusedV6UIBackupSha256':hashlib.sha256(seed.read_bytes()).hexdigest() if seed else None}
def observed_page(ctx,base,events,phase):
    p=ctx.new_page();p.set_default_timeout(20000)
    p.on('pageerror',lambda e:events.append(dict(phase=phase,type='pageerror',text=str(e))))
    p.on('request',lambda r:events.append(dict(phase=phase,type='offsite',url=r.url)) if r.url.startswith(('http:','https:')) and not r.url.startswith(base+'/') else None)
    p.on('console',lambda e:events.append(dict(phase=phase,type='console-error',text=e.text,location=e.location,route=p.url)) if e.type=='error' else None)
    p.on('requestfailed',lambda r:events.append(dict(phase=phase,type='requestfailed',url=r.url,resourceType=r.resource_type,failure=r.failure,route=p.url)))
    return p
def offline(browser,base,v7,out,events,sample=False,diagnose=False,v6=None):
    def start_cuttable():
        server=BurstServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(v7)))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        return server,f'http://127.0.0.1:{server.server_port}'
    def cut(server):server.shutdown();server.server_close()
    server,base=start_cuttable()
    # Fresh uncached Lab: no prior visit at all, in separate isolated browser context.
    c=browser.new_context(viewport={'width':375,'height':812},has_touch=True,is_mobile=True)
    p=observed_page(c,base,events,'expected-uncached')
    go(p,base,'/labs');activate(p,7)
    uncached='primitive-root-iso'
    paths=cache_urls(p)
    assert all('/edition/labs/'+uncached+'.js' not in x for x in paths.values()),paths
    cut(server);c.set_offline(True);go(p,base,'/labs/'+uncached)
    p.get_by_text("This lab hasn't been cached offline yet.",exact=True).wait_for()
    p.screenshot(path=out/'v7-uncached-lab-graceful-mobile.png')
    c.close()
    server,base=start_cuttable()
    c=browser.new_context(viewport={'width':1280,'height':800})
    p=observed_page(c,base,events,'cold-full-edition')
    go(p,base,'/labs');activate(p,7)
    paths0=cache_urls(p);all0=set(x for xs in paths0.values() for x in xs)
    reg=p.evaluate("async()=>{const {labs}=await import('/edition/labs/registry.js');return labs.map(l=>l.id)}")
    assert len(reg)==103 and len(set(reg))==103
    cat=p.evaluate("fetch('/catalog.json').then(x=>x.json())");chapters=cat['chapters']
    assert len(chapters)==129
    mains={'/edition/labs/'+x+'.js' for x in reg}
    assert not (mains&all0),'Cold fixture unexpectedly visited Labs before full download'
    helperpaths={'/edition/labs/'+str(x.relative_to(v7/'edition/labs')).replace('\\','/') for x in (v7/'edition/labs').rglob('*') if x.is_file() and x.suffix in ('.js','.mjs','.css')} - mains
    assert helperpaths<=all0,sorted(helperpaths-all0)
    fontpath='/edition/fonts/jetbrains-mono-latin-wght-normal.woff2'
    assert fontpath in all0,'JetBrains Mono not in SW CORE'
    # Create old runtime BEFORE the explicit offline cache, exactly the cache order causing global caches.match to prefer stale V6 bytes.
    legacy_path='/edition/labs/discrete-fourier.js'
    legacy_bytes=(v6/'edition/labs/discrete-fourier.js').read_bytes()
    expected_sha=hashlib.sha256((v7/'edition/labs/discrete-fourier.js').read_bytes()).hexdigest()
    old_sha=hashlib.sha256(legacy_bytes).hexdigest();assert expected_sha!=old_sha
    encoded=base64.b64encode(legacy_bytes).decode('ascii')
    p.evaluate("""async ([path,data])=>{const c=await caches.open('napkin-edition-read-canvas-6');await c.put(path,new Response(Uint8Array.from(atob(data),c=>c.charCodeAt(0)),{headers:{'Content-Type':'text/javascript'}}))}""",[legacy_path,encoded])
    # V6 full-text cache could already contain a fragment but lack its source metadata.
    fragment='/semantic/ch-1.fragment.html'
    seeded=p.evaluate("""async path=>{const c=await caches.open('napkin-offline-text-v1');const r=await fetch(path,{headers:{'X-Napkin-Text-Cache':'1'}});await c.put(path,r.clone());return await r.text()}""",fragment)
    settings(p);p.get_by_text('Cached 0 / 232 modules.',exact=True).wait_for()
    assert not p.evaluate("async()=>!!(await(await caches.open('napkin-offline-text-v1')).match('/edition/reader-source/ch-1.json'))")
    p.evaluate("""async ([path,data])=>{const c=await caches.open('napkin-offline-text-v1');await c.put(path,new Response(Uint8Array.from(atob(data),c=>c.charCodeAt(0)),{headers:{'Content-Type':'text/javascript'}}))}""",[legacy_path,encoded])
    p.get_by_role('button',name='Download full offline edition',exact=True).click()
    p.get_by_text('Cached 232 / 232 modules. Full text and Labs are available on this device.',exact=True).wait_for(timeout=180000)
    p.screenshot(path=out/'v7-full-offline-download.png')
    paths=cache_urls(p);offline_set=set(paths.get('napkin-offline-text-v1',[]))
    raw={'/edition/reader-source/ch-'+str(x['n'])+'.json' for x in chapters}
    expected=set('/semantic/ch-'+str(x['n'])+'.fragment.html' for x in chapters)|mains|raw
    assert len(expected)==361 and expected<=offline_set,sorted(expected-offline_set)
    assert p.evaluate("async path=>(await(await (await caches.open('napkin-offline-text-v1')).match(path)).text())",fragment)==seeded,'cached V6 fragment was replaced'
    raw_ok=p.evaluate("""async paths=>{const c=await caches.open('napkin-offline-text-v1');return (await Promise.all(paths.map(async path=>{const r=await c.match(path);return !!(await r.json())}))).every(Boolean)}""",sorted(raw))
    assert raw_ok
    cut(server);c.set_offline(True)
    # New page (not JS module cache), same browser Cache Storage. Every route truly remounts offline.
    p.close();p=observed_page(c,base,events,'full-offline-remount');go(p,base,'/labs')
    font=p.evaluate("""async path=>{const r=await fetch(path);return String.fromCharCode(...new Uint8Array(await r.arrayBuffer()).slice(0,4))}""",fontpath)
    assert font=='wOF2',font
    source=p.evaluate("fetch('/edition/reader-source/ch-1.json').then(r=>r.json())")
    assert isinstance(source,dict) and source,'Chapter source metadata unavailable offline'
    offline_sha=p.evaluate("""async path=>{const r=await fetch(path);const bytes=await r.arrayBuffer();return [...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(v=>v.toString(16).padStart(2,'0')).join('')}""",legacy_path)
    assert offline_sha==expected_sha,(offline_sha,expected_sha,old_sha,'stale V6 lab code selected offline')
    checked=[]
    for slug in ('primitive-root-iso','surface-gluing-cw') if diagnose else reg if not sample else LEGACY+('primitive-root-iso','surface-gluing-cw','cayley-hamilton-wedge','cauchy-integral-boundary','lln-skeleton-st-petersburg'):
        spa(p,'/labs/'+slug,'.lab-interactive[data-lab="'+slug+'"]')
        host=p.locator('.lab-interactive[data-lab="'+slug+'"]');ready(host)
        assert p.locator('.lab-offline').count()==0 and host.locator('p').filter(has_text='The laboratory could not load.').count()==0
        assert p.evaluate('document.documentElement.scrollWidth')<=1280
        checked.append(slug)
        if slug=='surface-gluing-cw':
            perturb(p,host,slug)
            poll(p,lambda:db(p,7,"return await db.get('settings','lab:'+arg)",slug),'offline interaction did not persist')
            p.screenshot(path=out/'v7-offline-new-lab-interaction.png')
        if len(checked)%10==0:print('OFFLINE remounted',len(checked),'/',len(reg),flush=True)
    # Real fragment parser/routing offline, not just Cache API membership.
    spa(p,'/read/ch-01-groups','.nr-chapter-head')
    p.locator('.nr-chapter-head').wait_for();assert p.locator('.nr-chapter-head').inner_text()
    p.screenshot(path=out/'v7-offline-reader.png')
    c.close()
    return {'serverListenerClosedBeforeEachOfflinePhase':True,'coldStartHadNoLabModules':True,'uncachedGracefulNotice':True,'fullOfflineCacheModules':len(chapters)+len(reg),'fullOfflineCacheResources':len(expected),'cachedRawReaderSources':len(raw),'v6CachedLabSha256':old_sha,'v7CurrentLabSha256':expected_sha,'offlineLabSelectedSha256':offline_sha,'allRawMetadataParseable':raw_ok,'jetBrainsMonoOfflineMagic':font,'v6PartialChapterRepairedWithoutReplacingFragment':True,'cachedBookFragments':len(chapters),'cachedLabModules':len(reg),'preCachedHelpers':sorted(helperpaths),'offlineRemounted':checked,'offlineReader':True}
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--v6-site',type=Path,default=ROOT/'.build-cache/v6-final/site')
    ap.add_argument('--v7-site',type=Path,default=ROOT/'site')
    ap.add_argument('--base',default='http://127.0.0.1:18677')
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--suite',choices=['upgrade','offline','all'],default='all')
    ap.add_argument('--sample',action='store_true')
    ap.add_argument('--diagnose-offline',action='store_true')
    ap.add_argument('--v6-backup',type=Path,help='Reuse a genuine V6 fixture UI export from a prior gate attempt')
    a=ap.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=True)
    events=[];result={'status':'INCOMPLETE','candidate':a.base,'v6LabsSha256':hashlib.sha256((a.v6_site/'edition/labs.js').read_bytes()).hexdigest(),'sample':a.sample,'diagnoseOffline':a.diagnose_offline}
    try:
        with sync_playwright() as pw:
            exe=os.getenv('CHROMIUM_PATH') or None
            b=pw.chromium.launch(executable_path=exe)
            if a.suite in ('upgrade','all'):result['upgrade']=upgrade(b,a.v6_site.resolve(),a.v7_site.resolve(),out,events,a.v6_backup)
            if a.suite in ('offline','all'):result['offline']=offline(b,a.base,a.v7_site.resolve(),out,events,a.sample,a.diagnose_offline,a.v6_site.resolve())
            b.close()
        fatal=[e for e in events if e['type'] in ('pageerror','offsite') or (e['type']=='console-error' and e['phase']!='expected-uncached' and 'ERR_INTERNET_DISCONNECTED' not in e['text'] and 'ERR_CONNECTION_REFUSED' not in e['text'])]
        assert not fatal,fatal
        result['status']='PASS'
    except Exception as e:
        result['error']=repr(e)
        raise
    finally:
        result['events']=events
        (out/'v7-compat-offline-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print('PASS compatibility and offline gate',flush=True)
if __name__=='__main__':main()
