"""Real Chromium migration from the original version-1 seven-store IndexedDB."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import tempfile,threading,functools,http.server,os,json
root=Path(__file__).resolve().parents[1]/'site'
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(root)));threading.Thread(target=srv.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{srv.server_port}'
with sync_playwright() as pw:
 exe=next((p for p in [pw.chromium.executable_path,r'C:\Program Files\Google\Chrome\Application\chrome.exe',r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe','/usr/bin/chromium'] if Path(p).is_file()),None)
 b=pw.chromium.launch(headless=True,**({'executable_path':exe} if exe else {}));ctx=b.new_context();page=ctx.new_page();page.goto(base+'/edition/theme-init.js')
 report=page.evaluate("""async()=>{const names=['progress','problemStates','annotations','chapterScratchpads','napkinBoards','reviewDeck','settings'];
 const seed={progress:{chapterId:'1',status:'reading',scrollAnchor:'def:group'}, problemStates:{problemId:'p1',status:'attempted'},annotations:{id:'n1',chapterId:'1',noteMarkdown:'Original note'},chapterScratchpads:{chapterId:'1',markdown:'Old handwriting',inkStrokes:[{points:[[1,2],[4,8]]}]},napkinBoards:{id:'personal',items:[{type:'book_pin',chapter:1,anchor:'def:group',title:'Old group card'}],connectors:[],strokes:[{points:[[4,5],[8,10]]}]},reviewDeck:{id:'card1',promptHtml:'Group',answerHtml:'A set…',nextReviewAt:0},settings:{theme:'sepia',fontScale:18}};
 const v=await new Promise((res,rej)=>{let q=indexedDB.open('napkin_workspace_v1',1);q.onupgradeneeded=()=>{for(let n of names)q.result.createObjectStore(n)};q.onerror=()=>rej(q.error);q.onsuccess=()=>res(q.result)});
 await new Promise((res,rej)=>{const t=v.transaction(names,'readwrite');for(let n of names)t.objectStore(n).put(seed[n],'original');t.oncomplete=res;t.onerror=()=>rej(t.error)});v.close();localStorage.setItem('napkin-atlas-notebook-v1','previous print state');
 const {db,stores,exportData,importData}=await import('/edition/storage.js');const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);let unchanged=true;for(let n of names)unchanged=unchanged&&equal(await db.get(n,'original'),seed[n]);
 const snapshot1={format:'napkin-workspace',version:1,data:Object.fromEntries(names.map(n=>[n,[['backup',seed[n]]]]))};let fresh={statementId:'def:group',status:'understood',updatedAt:1}, bookmark={id:'personal-ref',url:'https://example.org/math',title:'Private resource fixture',linkedNodeIds:['def:group'],noteMarkdown:'Local note'}, trail={id:'active',steps:[{nodeId:'def:group',label:'Group',chapterSlug:'ch-01-groups',visitedAt:2}]};
 await db.set('statementMastery','def:group',fresh);await db.set('externalBookmarks',bookmark.id,bookmark);await db.set('jumpTrails','active',trail);await importData(snapshot1,false);
 let oldImport=names.every(n=>snapshot1.data[n].length===1);for(let n of names)oldImport=oldImport&&equal(await db.get(n,'backup'),seed[n]);let out=await exportData();await db.del('externalBookmarks',bookmark.id);await importData(out,false);let newImport=equal(await db.get('externalBookmarks',bookmark.id),bookmark), newFields=equal(await db.get('statementMastery','def:group'),fresh)&&equal(await db.get('jumpTrails','active'),trail);
 return {unchanged,oldImport,newImport,newFields,schemaVersion:out.schemaVersion,stores:stores.length,legacy:localStorage.getItem('napkin-atlas-notebook-v1')};}""")
 assert report=={'unchanged':True,'oldImport':True,'newImport':True,'newFields':True,'schemaVersion':2,'stores':10,'legacy':'previous print state'},report
 print(json.dumps(report));b.close()
srv.shutdown()
