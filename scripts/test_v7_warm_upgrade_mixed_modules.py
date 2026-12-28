"""Reproduce a real V6/V7 mixed ES module graph with controlled localhost cache responses.
No production traffic or user profile. Stale cases deliberately emulate a test CDN; they are not claims about production headers.
"""
from __future__ import annotations
from pathlib import Path
from http.server import ThreadingHTTPServer
from urllib.parse import urlsplit
import argparse, functools, hashlib, importlib.util, io, json, os, re, socket, threading, time
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('serve',ROOT/'serve.py')
serve=importlib.util.module_from_spec(spec);spec.loader.exec_module(serve)
def sha(b):return hashlib.sha256(b).hexdigest()
LAB='/edition/labs.js'
ERR="does not provide an export named 'domainGroups'"
NOTE={'id':'repro-warm-note','chapterId':'1','blockId':'warm-test','kind':'note','color':'blue','textQuote':'Synthetic test quote','noteMarkdown':'Warm-upgrade test note','createdAt':1,'updatedAt':1}
class Server(ThreadingHTTPServer):
    request_queue_size=128
    daemon_threads=True
    def __init__(self,old,new,mode):
        self.old,self.new,self.mode=old,new,mode;self.version=6;self.events=[]
        super().__init__(('127.0.0.1',0),Handler)
class Handler(serve.Handler):
    def __init__(self,*a,**kw):super().__init__(*a,**kw)
    def log_message(self,*a):pass
    def copyfile(self,a,b):
        try:super().copyfile(a,b)
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
    def translate_path(self,path):
        original=self.directory
        self.directory=str(self.server.old if self.server.version==6 else self.server.new)
        try:return super().translate_path(path)
        finally:self.directory=original
    def send_head(self):
        path=urlsplit(self.path).path;sv=self.server
        if path==LAB:
            version=sv.version;mode=sv.mode if version==7 else 'normal';old=sv.old/'edition/labs.js';new=sv.new/'edition/labs.js'
            conditional={k:self.headers.get(k) for k in ('If-None-Match','If-Modified-Since','Cache-Control')}
            tag='"v6-'+sha(old.read_bytes())[:12]+'"'
            # Fixed validators for the supplied V6 bytes, deliberately misused in conditional304 scenario.
            stale_date='Fri, 25 Dec 2026 09:00:00 GMT'
            if version==7 and mode=='connection-failure':
                sv.events.append(dict(path=self.path,version=version,mode=mode,response='connection-closed',headers=conditional))
                self.close_connection=True
                try:self.connection.shutdown(socket.SHUT_RDWR)
                except OSError:pass
                return None
            if version==7 and mode=='conditional304' and (conditional['If-None-Match']==tag or conditional['If-Modified-Since']==stale_date):
                self.send_response(304);self.send_header('ETag',tag);self.send_header('Last-Modified',stale_date);self.end_headers()
                sv.events.append(dict(path=self.path,mode=mode,version=version,response=304,headers=conditional,validator=tag))
                return None
            is_old=version==6 or mode=='stale200'
            body=(old if is_old else new).read_bytes();tag0=tag if is_old else '"v7-'+sha(body)[:12]+'"'
            self.send_response(200);self.send_header('Content-Type','text/javascript');self.send_header('Content-Length',str(len(body)));self.send_header('ETag',tag0)
            self.send_header('Last-Modified',stale_date if is_old else 'Sat, 26 Dec 2026 03:00:00 GMT');self.end_headers()
            sv.events.append(dict(path=self.path,mode=mode,version=version,response=200,bodySha256=sha(body),bodyVersion=6 if is_old else 7,headers=conditional,validator=tag0))
            return io.BytesIO(body)
        return super().send_head()
def idb(p,action,store,key,value=None):
    return p.evaluate("""async ([action,store,key,value])=>new Promise((resolve,reject)=>{
      const r=indexedDB.open('napkin_workspace_v1',2);
      r.onerror=()=>reject(r.error);r.onsuccess=()=>{let db=r.result;let tx=db.transaction(store,action==='put'?'readwrite':'readonly');let s=tx.objectStore(store);let q=action==='put'?s.put(value,key):s.get(key);tx.oncomplete=()=>{db.close();resolve(q.result)};tx.onerror=()=>{db.close();reject(tx.error)}}
    })""",[action,store,key,value])
def open_page(p,base,route,ready=True):
    response=p.goto(base+route,wait_until='domcontentloaded',timeout=45000);assert response and response.ok,(route,response.status if response else None)
    if ready:p.wait_for_function('window.napkinReady===true',timeout=25000)
def control(p):
    p.evaluate("async()=>{await navigator.serviceWorker.ready}")
    p.wait_for_function("!!navigator.serviceWorker.controller",timeout=25000)
def wait_boot(p):
    p.wait_for_function("window.napkinReady===true || !!document.querySelector('.error-panel')",timeout=25000)
    return bool(p.evaluate('window.napkinReady===true'))
def spa(p,route,selector):
    p.evaluate("route=>{history.pushState(null,'',route);dispatchEvent(new PopStateEvent('popstate'))}",route)
    p.locator(selector).first.wait_for(state='attached',timeout=25000)
def cached_assets(p):
    return p.evaluate("""async()=>Object.fromEntries(await Promise.all((await caches.keys()).map(async k=>[k,(await(await caches.open(k)).keys()).map(r=>new URL(r.url).pathname)])))""")
def setup(ctx,base,oldver):
    p=ctx.new_page()
    open_page(p,base,'/labs/dihedral-cayley')
    control(p)
    h=p.locator('.lab-interactive')
    h.locator('button[data-op="r"]').wait_for()
    h.locator('button[data-op="r"]').click()
    p.wait_for_function("""()=>new Promise(r=>{const q=indexedDB.open('napkin_workspace_v1',2);q.onsuccess=()=>{const db=q.result,t=db.transaction('settings'),f=t.objectStore('settings').get('lab:dihedral-cayley');t.oncomplete=()=>{db.close();r(!!f.result?.d)}}})""")
    lab=idb(p,'get','settings','lab:dihedral-cayley')
    idb(p,'put','annotations','repro-warm-note',NOTE)
    # The first page can mount before SW claim; a true controlled reload caches the actual lab module.
    open_page(p,base,'/labs/dihedral-cayley')
    p.locator('.lab-interactive button[data-op="r"]').wait_for()
    spa(p,'/read/ch-01-groups','.nr-chapter-head')
    p.wait_for_function("performance.getEntriesByType('resource').some(e=>e.name.includes('reader-source/ch-1.json'))",timeout=15000)
    spa(p,'/','.at-stage .at-field')
    keys=p.evaluate("caches.keys()")
    release=re.search(r'/edition-release/([a-f0-9]{24})/',p.content())
    key='napkin-release-shell-'+release[1] if release else f'napkin-shell-canvas-{oldver}'
    assert key in keys,keys
    old_exports=p.evaluate("async()=>Object.keys(await import('/edition/labs.js'))")
    return p,lab,keys,old_exports,cached_assets(p)
def scenario(browser,old,new,mode,out,oldver=6,strict=False):
    server=Server(old,new,mode);t=threading.Thread(target=server.serve_forever,daemon=True);t.start();base=f'http://127.0.0.1:{server.server_port}'
    ctx=browser.new_context(viewport={'width':1280,'height':800});record={'mode':mode,'oldVersion':oldver};errs=[];responses=[];requests=[]
    try:
        p,lab,keys,old_exports,old_cached=setup(ctx,base,oldver)
        old_warm=[x for urls in old_cached.values() for x in urls if x.endswith(('labs/dihedral-cayley.js','semantic/ch-1.fragment.html','reader-source/ch-1.json'))]
        record.update(oldLabState=lab,oldCacheKeys=keys,oldExports=old_exports,oldWarmRepresentativeAssets=old_warm)
        assert any(x.endswith('labs/dihedral-cayley.js') for x in old_warm) and any(x.endswith('reader-source/ch-1.json') for x in old_warm),old_warm
        p.on('pageerror',lambda e:errs.append({'type':'pageerror','text':str(e)}))
        p.on('console',lambda e:errs.append({'type':'console','text':e.text,'location':e.location}) if e.type=='error' else None)
        p.on('requestfailed',lambda r:requests.append({'url':r.url,'error':r.failure}))
        def received(r):
            if urlsplit(r.url).path in (LAB,'/edition/atlas.js','/edition/shell.js','/sw.js'):
                responses.append({'url':r.url,'status':r.status,'fromServiceWorker':r.from_service_worker})
        p.on('response',received)
        server.version=7
        # Real reload while prior service worker remains installed. No reset, no cache deletion.
        open_page(p,base,'/',ready=False)
        record['ready']=wait_boot(p)
        p.wait_for_timeout(300)
        record['bodyExcerpt']=p.locator('body').inner_text()[:1000]
        record['exactError']=ERR in record['bodyExcerpt'] or any(ERR in e['text'] for e in errs)
        record['actualAtlas']=p.locator('.at-stage .at-field').count()==1 and p.locator('.at-islands [data-node]').count()>0
        record['actualAtlasNodes']=p.locator('.at-islands [data-node]').count()
        record['legacyPoisonRequestsAfterSwitch']=[r for r in server.events if r['version']==7 and r['mode']!='normal']
        record['visibleErrorPanels']=p.locator('.error-panel:visible').count()
        record['loadedReleaseModules']=p.evaluate("()=>performance.getEntriesByType('resource').map(x=>new URL(x.name).pathname).filter(x=>x.startsWith('/edition-release/')&&x.endsWith('.js'))")
        record['loadedNamespace']=p.evaluate("()=>[...document.querySelectorAll('script[src]')].map(x=>x.getAttribute('src')).find(x=>x?.startsWith('/edition-release/')&&x.includes('shell.js')) || performance.getEntriesByType('resource').map(x=>new URL(x.name).pathname).find(x=>x.startsWith('/edition-release/')&&x.endsWith('/shell.js'))")
        if strict:
            expected=re.search(r'/edition-release/[a-f0-9]+/shell\.js',(new/'index.html').read_text(encoding='utf-8'))
            assert expected and record['loadedNamespace'] and expected.group() in record['loadedNamespace'],(record['loadedNamespace'],expected)
            ns=expected.group().rsplit('/',1)[0]+'/'
            for name in ('shell.js','labs.js','atlas.js'):
                assert ns+name in record['loadedReleaseModules'],(name,record['loadedReleaseModules'])
            assert not record['legacyPoisonRequestsAfterSwitch'],record['legacyPoisonRequestsAfterSwitch']
        record['warmCacheKeys']=p.evaluate("caches.keys()")
        record['notesExact']=idb(p,'get','annotations','repro-warm-note')==NOTE
        record['labStateExact']=idb(p,'get','settings','lab:dihedral-cayley')==lab
        assert record['notesExact'] and record['labStateExact']
        p.screenshot(path=out/f'warm-{oldver}-{mode}.png')
        # Import graph already evaluated during boot; establish the actual namespace, not only response headers.
        if not strict:
            try:record['actualModuleExports']=p.evaluate("async()=>Object.keys(await import('/edition/labs.js'))")
            except Exception as e:record['moduleProbeError']=repr(e)
        if strict and record['actualAtlas']:
            p.evaluate("()=>{history.pushState(null,'','/labs');dispatchEvent(new PopStateEvent('popstate'))}")
            p.wait_for_function("document.querySelectorAll('.lab-card').length===103",timeout=20000)
            record['galleryCount']=p.locator('.lab-card').count()
            p.evaluate("()=>{history.pushState(null,'','/');dispatchEvent(new PopStateEvent('popstate'))}")
            p.locator('.at-stage .at-field').wait_for()
            p.screenshot(path=out/f'warm-{oldver}-{mode}-actual-canvas.png')
        # For successful regular upgrade, test an actual controlled full-offline warm reload after V7 activation.
        if mode=='normal' and record['ready']:
            if strict:
                spa(p,'/read/ch-01-groups','.nr-chapter-head')
                p.wait_for_function("performance.getEntriesByType('resource').some(e=>e.name.includes('reader-source/ch-1.json'))",timeout=15000)
                raw_url=p.evaluate("()=>performance.getEntriesByType('resource').map(e=>e.name).filter(x=>x.includes('reader-source/ch-1.json')).at(-1)")
                raw_online=p.evaluate("u=>fetch(u).then(r=>r.json())",raw_url)
                spa(p,'/labs/dihedral-cayley','.lab-interactive button[data-op="r"]')
                assert idb(p,'get','settings','lab:dihedral-cayley')==lab
                spa(p,'/','.at-stage .at-field')
            root_html=(new/'index.html').read_text(encoding='utf-8')
            worker=re.search(r'/sw-[A-Za-z0-9]+\.js',root_html)
            if strict and worker:
                p.wait_for_function("expected=>navigator.serviceWorker.controller?.scriptURL.endsWith(expected)",arg=worker.group(),timeout=45000)
                record['activeReleaseWorker']=p.evaluate('navigator.serviceWorker.controller.scriptURL')
            p.evaluate("async()=>{await(await navigator.serviceWorker.getRegistration()).update()}")
            p.wait_for_function("navigator.serviceWorker.getRegistration().then(r=>!r.installing&&!r.waiting&&r.active?.state==='activated')",timeout=30000)
            if not strict:p.wait_for_function("caches.keys().then(k=>k.some(x=>x.includes('canvas-7')))",timeout=30000)
            server.shutdown();server.server_close();ctx.set_offline(True)
            try:
                open_page(p,base,'/',ready=False);record['fullOfflineWarmReady']=wait_boot(p)
                record['fullOfflineExactError']=ERR in p.locator('body').inner_text()
                record['fullOfflineActualAtlas']=p.locator('.at-stage .at-field').count()==1 and p.locator('.at-islands [data-node]').count()>0
                record['offlineNotesExact']=idb(p,'get','annotations','repro-warm-note')==NOTE
                record['offlineLabStateExact']=idb(p,'get','settings','lab:dihedral-cayley')==lab
                p.screenshot(path=out/f'warm-{oldver}-{mode}-offline.png')
                if strict:
                    spa(p,'/read/ch-01-groups','.nr-chapter-head')
                    result=p.evaluate("u=>fetch(u).then(r=>r.json())",raw_url)
                    record['offlineReaderSourceExact']=result==raw_online
                    record['offlineReaderChapter']=p.locator('.nr-chapter-head').inner_text()[:120]
                    p.screenshot(path=out/f'warm-{oldver}-offline-reader-source.png')
                    spa(p,'/labs/dihedral-cayley','.lab-interactive button[data-op="r"]')
                    record['offlineLabMounted']=p.locator('.lab-interactive svg').count()>0
                    record['offlineLabStateExact']=idb(p,'get','settings','lab:dihedral-cayley')==lab
                    p.screenshot(path=out/f'warm-{oldver}-offline-cached-lab.png')
            except Exception as e:record['offlineException']=repr(e)
        return record
    except Exception as e:
        record['harnessException']=repr(e);return record
    finally:
        record.update(console=errs,networkResponses=responses,requestFailures=requests,serverRequests=server.events)
        ctx.close()
        if t.is_alive():server.shutdown();server.server_close()
def run(old,new,out,modes,oldver,strict=False):
    out.mkdir(parents=True,exist_ok=True)
    data={'oldPath':str(old),'newPath':str(new),'oldLabsSha256':sha((old/'edition/labs.js').read_bytes()),'newLabsSha256':sha((new/'edition/labs.js').read_bytes()),'scenarios':[]}
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None)
            for mode in modes:
                r=scenario(b,old,new,mode,out,oldver,strict);data['scenarios'].append(r)
                print(mode,'ready=',r.get('ready'),'exactError=',r.get('exactError'),'exception=',r.get('harnessException'),flush=True)
                # Write progress atomically after each case, even if a later timeout.
                (out/'warm-upgrade-audit.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
            b.close()
        if strict:
            assert all(r.get('ready') and r.get('actualAtlas') and r.get('galleryCount')==103 and not r.get('visibleErrorPanels') and not r.get('exactError') and r.get('notesExact') and r.get('labStateExact') and not r.get('harnessException') and (r['mode']!='normal' or (r.get('fullOfflineWarmReady') and r.get('fullOfflineActualAtlas') and r.get('offlineNotesExact') and r.get('offlineLabStateExact') and r.get('offlineReaderSourceExact') and r.get('offlineLabMounted') and not r.get('fullOfflineExactError'))) for r in data['scenarios']),data
    finally:(out/'warm-upgrade-audit.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--old',type=Path,default=ROOT/'.build-cache/v6-final/site')
    a.add_argument('--new',type=Path,default=ROOT/'.build-cache/v7-final-r5/site')
    a.add_argument('--old-ver',type=int,default=6)
    a.add_argument('--modes',nargs='+',choices=['normal','stale200','conditional304','connection-failure'],default=['normal','stale200','conditional304','connection-failure'])
    a.add_argument('--output',type=Path,required=True);a.add_argument('--strict',action='store_true')
    v=a.parse_args();run(v.old.resolve(),v.new.resolve(),v.output,v.modes,v.old_ver,v.strict)
