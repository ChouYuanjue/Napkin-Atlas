"""Actual-browser and data audit for Neon v4 Full Napkin Panorama (no named screenshot overwrite outside output)."""
from pathlib import Path
import argparse,functools,http.server,threading,os,json,gzip,hashlib,time,statistics,math
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
    def copyfile(self,src,dest):
        try: super().copyfile(src,dest)
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
def run(out):
    out.mkdir(exist_ok=True,parents=True)
    data=ROOT/'site/edition/data';raw=(data/'panorama-layout.json').read_bytes();layout=json.loads(raw);audit=json.loads((data/'panorama-audit.json').read_text(encoding='utf8'));g=json.loads((data/'graph-deep.json').read_text(encoding='utf8'))
    assert gzip.decompress((data/'panorama-layout.json.gz').read_bytes())==raw
    assert audit['digraphDomains']==19 and audit['numberedChapters']==95 and audit['modules']==129 and audit['supplementalTerritories']==2
    assert audit['statementNodes']==2705 and audit['externalNodes']==34 and audit['bundledEdges']==1043
    assert audit['chapterPlateOverlaps']==audit['statementNodeOverlaps']==audit['domainCorridorConflicts']==audit['territoryOverlaps']==audit['territoryLabelOverlaps']==0
    assert min(audit['bookFramingLabelClearancePx'].values())>=20
    assert len((data/'panorama-layout.json.gz').read_bytes())<220*1024
    assert audit['drawnShelfExternalEdges']+audit['inspectorOnlyExternalEdges']==329
    assert set(x[0] for x in layout['nodes'])==set(g['statements'])
    assert not audit['missingNodeIds'];assert audit['sourceGraphSHA256']==hashlib.sha256((data/'graph-deep.json').read_bytes()).hexdigest()
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT/'site'));threading.Thread(target=srv.serve_forever,daemon=True).start();home=f'http://127.0.0.1:{srv.server_port}/';errors=[];offsite=[];console_errors=[]
    def geometry(p):
        coords=p.locator('.np-promoted').evaluate_all('els=>els.map(e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.width,r.height]})')
        assert len(coords)<=16,len(coords)
        for i,a in enumerate(coords):
            assert 249<=a[2]<=251 and a[3]<=151,a
            for b in coords[:i]:
                assert not(a[0]<b[0]+b[2]+13.4 and a[0]+a[2]+13.4>b[0] and a[1]<b[1]+b[3]+13.4 and a[1]+a[3]+13.4>b[1]),(a,b)
        return len(coords)
    def label_geometry(p):
        # Independent browser audit of the actual rectangles passed to Canvas2D painting,
        # using the exact current camera, not only compiler's world territory rectangles.
        data=p.locator('.np-root').evaluate("e=>({labels:JSON.parse(e.dataset.panoramaTerritoryLabels),camera:JSON.parse(e.dataset.panoramaTerritoryCamera)})")
        z=data['camera']['z'];X=data['camera']['x'];Y=data['camera']['y'];W=data['camera']['w'];H=data['camera']['h']
        def screen(r):return [(r[0]-X)*z+W/2,(r[1]-Y)*z+H/2,r[2]*z,r[3]*z]
        def collide(a,b):return a[0]<b[0]+b[2]+.5 and b[0]<a[0]+a[2]+.5 and a[1]<b[1]+b[3]+.5 and b[1]<a[1]+a[3]+.5
        terr=[(d['id'],screen(d['rect'])) for d in layout['domains']]+[(d['title'],screen(d['rect'])) for d in layout['auxiliary']]
        plate=[(n['n'],screen(n['rect'])) for n in layout['chapters']]
        collisions=[]
        assert len(data['labels'])==21,len(data['labels'])
        for i,a in enumerate(data['labels']):
            r=a['rect'];owner=a['owner'];assert r[0]>=0 and r[1]>=0 and r[0]+r[2]<=W and r[1]+r[3]<=H,(owner,r,W,H)
            collisions += [(owner,'territory',n) for n,t in terr if n!=owner and collide(r,t)]
            collisions += [(owner,'chapter',n) for n,t in plate if collide(r,t)]
            collisions += [(owner,'label',b['owner']) for b in data['labels'][:i] if collide(r,b['rect'])]
        fr=next(a['rect'] for a in data['labels'] if a['owner']=='Book Framing & Appendices')
        clearance={n:fr[1]-r[1]-r[3] for n,r in terr if n in ['alg-top-2','alg-geo-2-3']}
        assert not collisions,collisions
        assert min(clearance.values())>=20,clearance
        prob=next(a['rect'] for a in data['labels'] if a['owner'].startswith('Probability'))
        # Inspector overlay cannot cover the corrected Probability pill in the spotlight proof.
        ins=p.locator('.np-inspector')
        if ins.is_visible():
            cr=p.locator('.np-sheet').bounding_box();ir=ins.bounding_box()
            assert not collide(prob,[ir['x']-cr['x'],ir['y']-cr['y'],ir['width'],ir['height']]),(prob,ir)
        # Actual unedited canvas image contains distinct painted colors inside each title pill.
        pixels=p.locator('.np-sheet').evaluate("""(cv,labels)=>{const ctx=cv.getContext('2d'),s=cv.width/cv.clientWidth;return labels.map(l=>{const r=l.rect,im=ctx.getImageData(Math.floor((r[0]+2)*s),Math.floor((r[1]+2)*s),Math.max(1,Math.floor((r[2]-4)*s)),Math.max(1,Math.floor((r[3]-4)*s))).data,colors=new Set();for(let i=0;i<im.length;i+=4)colors.add((im[i]<<16)|(im[i+1]<<8)|im[i+2]);return [l.owner,colors.size]})}""",data['labels'])
        assert all(n>1 for _,n in pixels),pixels
        data.update(territoryLabelOverlaps=len(collisions),bookFramingLabelClearancePx=clearance,pixelColorCounts=pixels)
        print('actual 21 canvas labels, no overlaps; framing clearance',clearance,flush=True)
        return data
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
        def pg(theme='paper',w=1280,h=800,mobile=False):
            ctx=browser.new_context(viewport={'width':w,'height':h},device_scale_factor=1,has_touch=mobile,is_mobile=mobile)
            p=ctx.new_page();p.add_init_script("localStorage.setItem('napkin-edition-theme',"+json.dumps(theme)+")");p.on('pageerror',lambda e:errors.append(str(e)));p.on('console',lambda e:console_errors.append(e.text) if e.type=='error' else None);p.on('request',lambda r:offsite.append(r.url) if r.url.startswith(('https:','http:')) and not r.url.startswith(home) else None);p.set_default_timeout(16000);return p
        def panorama(p,route='panorama'):
            p.goto(home+route);p.wait_for_selector('[data-panorama-ready=true]');p.evaluate('document.fonts.ready');p.wait_for_timeout(80);return p.locator('.np-root')
        def search(p,q,expected):
            p.locator('.np-search input').fill(q);p.wait_for_selector('.np-results button');p.locator('.np-search input').press('Enter');p.wait_for_function('id=>document.querySelector(".np-root").dataset.panoramaSelected===id',arg=expected);p.wait_for_selector('.np-inspector h2');p.wait_for_timeout(650)
        p=pg();req=[];p.on('request',lambda r:req.append(r.url));p.goto(home);p.wait_for_selector('.at-overview');p.wait_for_timeout(250)
        assert not [x for x in req if 'panorama.js' in x or 'panorama-layout.json' in x or 'panorama-model.js' in x or 'panorama.css' in x],req
        trigger=p.get_by_role('link',name='Full Napkin Panorama (all 95 chapters & 2,705 statements)')
        assert trigger.is_visible();assert p.locator('.at-overview').count()==19
        p.mouse.move(1268,28);p.screenshot(path=out/'v4-default-landing-unchanged-1280-paper.png');trigger.click();p.wait_for_selector('[data-panorama-ready=true]');assert p.url.endswith('/panorama')
        p=pg();root=panorama(p);ds=root.evaluate('e=>({...e.dataset})');cold=p.evaluate('performance.getEntriesByName("napkin-panorama-first-frame").at(-1).startTime')
        print('cold navigation-to-first frame',cold,'mount',ds['panoramaFirstMs'],'after fetch',ds['panoramaAfterFetchMs'],'index ms',ds['panoramaQuadtreeMs'])
        assert cold<400 and float(ds['panoramaAfterFetchMs'])<150,(cold,ds)
        assert ds['panoramaLod']=='0' and int(ds['panoramaVisibleNodes'])==2705
        assert p.locator('[data-layer="0"]').is_checked() and not p.locator('[data-layer="1"]').is_checked() and not p.locator('[data-layer="2"]').is_checked()
        labelproof={'overview':label_geometry(p)};p.screenshot(path=out/'v4-panorama-overview-1280-paper.png')
        p.get_by_role('button',name='Theorems',exact=True).click();assert p.get_by_role('button',name='Theorems',exact=True).get_attribute('aria-pressed')=='true';p.locator('[data-layer="1"]').check();p.get_by_role('button',name='Provenance legend').click();p.wait_for_timeout(100);p.screenshot(path=out/'v4-panorama-vocab-layer-1280-paper.png')
        p=pg('ink');root=panorama(p);search(p,'§86.9','sec:example_spec_Zc60');p.locator('[data-layer="2"]').check();p.get_by_role('button',name='Fit All').click();p.wait_for_timeout(600);assert root.get_attribute('data-panorama-selected')=='sec:example_spec_Zc60' and root.get_attribute('data-panorama-lod')=='0'
        assert 'ref:vakil' in root.get_attribute('data-panorama-neighbors');assert p.locator('.np-inspector math').count()>0;labelproof['spotlight']=label_geometry(p);p.screenshot(path=out/'v4-panorama-spotlight-1280-ink.png');(out/'territory-label-browser-audit.json').write_text(json.dumps(labelproof,ensure_ascii=False,indent=2),encoding='utf8')
        p=pg('sepia',1440,900);root=panorama(p);search(p,'Definition 1.1.3','def:group');p.get_by_role('button',name='Close Inspector').click();p.wait_for_timeout(160)
        count=geometry(p);assert root.get_attribute('data-panorama-lod')=='3' and count>1 and p.locator('.np-promoted math').count()>0,(count,root.evaluate('e=>({...e.dataset})'))
        p.screenshot(path=out/'v4-panorama-zoom-lod3-1440-sepia.png')
        p=pg();root=panorama(p);search(p,'Problem 4H','prob:akizuki');assert 'prob:artinian' in root.get_attribute('data-panorama-neighbors') and 'ch-5-stmt-63' in root.get_attribute('data-panorama-neighbors')
        assert p.locator('.np-inspector math').count()>0 and geometry(p)>0
        p.locator('.np-inspector').get_by_role('button',name='Pin to My Board').click();p.wait_for_timeout(250);p.reload();p.wait_for_selector('[data-panorama-ready=true]');assert p.evaluate("async()=>{const {db}=await import('/edition/storage.js?v=connected-1');return (await db.all('napkinBoards')).some(b=>b.items.some(i=>i.statementId==='prob:akizuki'))}")
        # Actual 75-frame pan and zoom sequence through all LODs; record rAF wall-time intervals.
        p=pg();root=panorama(p);res=p.evaluate("""async()=>{const s=document.querySelector('.np-sheet'),r=s.getBoundingClientRect(),root=document.querySelector('.np-root'),d=[],lods=new Set([+root.dataset.panoramaLod]),first=+root.dataset.panoramaZoom;let prev=performance.now();for(let i=0;i<75;i++){await new Promise(f=>requestAnimationFrame(f));let t=performance.now();if(i>2)d.push(t-prev);prev=t;let dy=i<40?-Math.log(1.095)/.0024:i<60?Math.log(1.095)/.0024:0;s.dispatchEvent(new WheelEvent('wheel',{bubbles:true,cancelable:true,ctrlKey:i<60,deltaY:dy,deltaX:i>=60?4:0,clientX:r.left+r.width*.32,clientY:r.top+r.height*.32}));lods.add(+root.dataset.panoramaLod)}await new Promise(f=>requestAnimationFrame(f));lods.add(+root.dataset.panoramaLod);d.sort((a,b)=>a-b);return {median:d[d.length>>1],p95:d[Math.floor(d.length*.95)],max:d.at(-1),lods:[...lods],intervals:d}}""")
        print('75-frame actual sweep', {k:v for k,v in res.items() if k!='intervals'});assert set(res['lods'])=={0,1,2,3} and res['p95']<=20,res
        p.get_by_role('button',name='Fit All').click();p.wait_for_timeout(550);r=p.locator('.np-sheet').bounding_box()
        for i in range(50):p.mouse.move(r['x']+100+i%10*90,r['y']+100+i//10*105)
        hover=float(root.get_attribute('data-panorama-hover-median'));assert hover<1,hover;print('50 pointer quadtree median',hover)
        for theme in ['paper','sepia','ink']:
            p=pg(theme,375,812,True);root=panorama(p,'?lens=panorama')
            assert p.evaluate('document.documentElement.scrollWidth<=375')
            p.get_by_role('button',name='Filters & Search').click();search(p,'Problem 4H','prob:akizuki');p.get_by_role('button',name='Close Inspector').click();p.get_by_role('button',name='Filters & Search').click();p.wait_for_timeout(220)
            # Physically tap a real source statement center not obstructed by a promoted DOM card.
            r=p.locator('.np-sheet').bounding_box();ds=root.evaluate('e=>({...e.dataset})');z=float(ds['panoramaZoom']);X=float(ds['panoramaViewX']);Y=float(ds['panoramaViewY']);candidates=[]
            for n in layout['nodes']:
                x=(n[1]-X)*z+r['width']/2;y=(n[2]-Y)*z+r['height']/2
                if 15<x<360 and 130<y<r['height']-150:
                    target=p.evaluate("([x,y])=>document.elementFromPoint(x,y)?.classList.contains('np-sheet')",[r['x']+x,r['y']+y])
                    if target:candidates.append((x,y,n[0]));break
            assert candidates,'No exposed real base node to tap in mobile viewport'
            x,y,id=candidates[0];p.touchscreen.tap(r['x']+x,r['y']+y);p.wait_for_selector('.np-inspector');assert p.locator('.np-inspector').is_visible()
            assert p.evaluate('document.documentElement.scrollWidth<=375')
            if theme=='ink':p.screenshot(path=out/'v4-panorama-mobile-375-ink.png')
        assert not errors,errors;assert not offsite,offsite;assert not console_errors,console_errors
        print('PASS exact corpus/edges/geometry, default lazy, cold timing, all LODs, reciprocal real provenance neighbors, pin persist, all mobile themes with actual tap and no horizontal overflow/page errors/offsite calls')
        browser.close()
    srv.shutdown();(out/'panorama-audit.json').write_bytes((data/'panorama-audit.json').read_bytes())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=ROOT/'.test-tmp'/'screens'/'panorama');run(p.parse_args().output)
