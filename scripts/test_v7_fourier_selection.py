"""A pre-V7 Fourier record opens unmodified; selected sample, edit and live pin survive reload."""
from pathlib import Path
import argparse,json,os,time
from playwright.sync_api import sync_playwright
from verify_v7_compat_offline import db,go,poll
LEGACY=dict(n=16,samples=[0.125]*16,flags=[True]*16,phase=.2)
def run(base,out):
    if out:out.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None)
        c=b.new_context(viewport={'width':1280,'height':800})
        q=c.new_page();route='/labs/discrete-fourier'
        go(q,base,route)
        db(q,7,"await db.set('settings','lab:discrete-fourier',arg)",LEGACY)
        go(q,base,route)
        i=q.get_by_label('Sample',exact=True);h=q.get_by_label('Height',exact=True);i.wait_for()
        assert i.input_value()=='0' and float(h.input_value())==.125
        assert db(q,7,"return await db.get('settings','lab:discrete-fourier')")==LEGACY
        # Home+keyboard is a real, accessible control action.
        i.focus();i.press('Home')
        for _ in range(14):i.press('ArrowRight')
        state=poll(q,lambda:(lambda x:x if x.get('selected')==14 else None)(db(q,7,"return await db.get('settings','lab:discrete-fourier')")),'selected sample did not persist')
        h.focus();h.press('Home')
        for _ in range(80):h.press('ArrowRight')
        state=poll(q,lambda:(lambda x:x if abs(x['samples'][14]-.5)<1e-9 else None)(db(q,7,"return await db.get('settings','lab:discrete-fourier')")),'sample edit did not persist')
        assert state['selected']==14 and all(x==.125 for k,x in enumerate(state['samples']) if k!=14)
        snapshot=state.copy()
        go(q,base,route);i.wait_for()
        assert i.input_value()=='14' and float(h.input_value())==.5
        assert q.locator('.rl-output').inner_text().startswith('f(14) = 0.5')
        assert db(q,7,"return await db.get('settings','lab:discrete-fourier')")==snapshot
        q.get_by_role('button',name='Pin to Board',exact=True).click()
        item=poll(q,lambda:next((it for board in db(q,7,"return await db.all('napkinBoards')") for it in board['items'] if it.get('labId')=='discrete-fourier' and it.get('state')==snapshot),None),'exact pin missing')
        if out:q.screenshot(path=out/'v7-fourier-selected14-restore.png')
        go(q,base,'/?view=atlas&board=atlas-overlay&pin='+item['id'])
        host=q.locator('[data-item="'+item['id']+'"] .lab-interactive')
        assert host.get_by_label('Sample',exact=True).input_value()=='14'
        assert float(host.get_by_label('Height',exact=True).input_value())==.5
        if out:q.screenshot(path=out/'v7-fourier-selected14-old-pin.png')
        c.close();b.close()
    res={'legacyRecordUnmodified':True,'selected':14,'editedValue':.5,'other15SamplesExact':True,'reloadedControlsExact':True,'pinSnapshotExact':True,'pinnedControlsExact':True}
    if out:(out/'v7-fourier-sample-selection-audit.json').write_text(json.dumps(res,indent=2),encoding='utf8')
    print('PASS Fourier: legacy shape untouched; selected f(14)=.5 across reload and true board pin.',flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--base',default='http://127.0.0.1:18677');ap.add_argument('--output',type=Path);a=ap.parse_args();run(a.base,a.output)
