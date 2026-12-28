"""Portable, source-preserving V7 Lab registry and dependency gate."""
from pathlib import Path
import argparse,json,re,subprocess,shutil,unicodedata
from bs4 import BeautifulSoup
from lab_registry import read_labs
ROOT=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--site',type=Path,default=ROOT/'site');ap.add_argument('--out',type=Path);args=ap.parse_args();site=args.site.resolve()
labs=read_labs(site);assert len(labs)==103
known={'dihedral-cayley','metric-balls','quotient-normal','linear-map-2d','discrete-fourier','orbit-stabilizer','quantum-circuit','epsilon-delta','complex-contour','covering-helix','commutative-chaser','spec-explorer'}
assert {l['id'] for l in labs if l['legacy']}==known
assert len([l for l in labs if not l['legacy']])==91
assert {l['designIndex'] for l in labs if not l['legacy']}==set(range(1,93))-{26}
assert not (site/'edition/labs/qft-period-continued-frac.js').exists()
cat=json.loads((site/'catalog.json').read_text(encoding='utf8'));chapters={x['n']:x for x in cat['chapters']}
slug=lambda s:re.sub('[^a-z0-9]+','-',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('-')
heading_checks=[]
for l in labs:
    assert len(l['tagline'])<=95 and l['description'] and l['keywords'],l['id']
    n=l['chapters'][0];expected=f'ch-{n:02d}-{slug(chapters[n]["title"])}' if n<95 else slug(chapters[n]['title'])
    assert l['moduleId']==expected,l
    assert (site/'edition/labs'/f"{l['id']}.js").is_file(),l
    assert (site/'labs'/l['id']/'index.html').is_file(),l
    for n in l['chapters']:
        assert n in chapters
        meta=l['sectionMap'][str(n)]
        soup=BeautifulSoup((site/f'semantic/ch-{n}.fragment.html').read_text(encoding='utf8'),'html.parser')
        h=soup.find('h2',id=meta['anchor']);assert h,(l['id'],n,meta)
        for a in h.select('annotation, annotation-xml'):a.decompose()
        normalized=' '.join(h.get_text().split());assert normalized==meta['heading'],(l['id'],n,normalized,meta['heading'])
        heading_checks.append({'id':l['id'],'chapter':n,'anchor':h['id'],'heading':normalized})
    assert l['sectionAnchor']==l['sectionMap'][str(l['chapters'][0])]['anchor']
    assert l['sectionHeading']==l['sectionMap'][str(l['chapters'][0])]['heading']
sw=(site/'sw.js').read_text(encoding='utf8')
ids={l['id'] for l in labs};helpers=[]
config=re.search(r'^const BUILD=(\{.*\});',sw,re.M)
build=json.loads(config[1]) if config else None
if build:
    assert build['prefix']=='/edition-release/'+build['release']+'/'
    assert (site/('sw-'+build['release']+'.js')).read_text(encoding='utf8')==sw
    for asset in (site/'edition/labs').rglob('*'):
        if asset.is_file() and asset.suffix in ('.js','.mjs','.css'):
            rel=asset.relative_to(site/'edition').as_posix()
            assert rel in build['core'] and rel in build['assets'],rel
            frozen=site/build['prefix'].strip('/')/rel
            assert frozen.read_bytes()==asset.read_bytes().replace(b'/edition/',build['prefix'].encode()),rel
for p in (site/'edition/labs').rglob('*'):
    if p.is_file() and p.suffix in ('.js','.css') and not (p.parent.name=='labs' and p.stem in ids):
        path='/'+p.relative_to(site).as_posix()
        if not build:assert "'"+path+"'" in sw or '"'+path+'"' in sw,path
        helpers.append(path)
for path in [site/'edition/labs.js',site/'edition/atlas.js']:
    s=path.read_text(encoding='utf8');assert not re.search(r'12 Math Labs|Math Labs \(12\)|Twelve mathematical experiments|Search 12 Math Labs',s),path
if not shutil.which('node'):raise RuntimeError('Node is required for Lab module import/syntax audit')
program="""import {pathToFileURL} from 'node:url';import {resolve} from 'node:path';const dir=process.argv[1];const {labs}=await import(pathToFileURL(resolve(dir,'registry.js')));const {sketch}=await import(pathToFileURL(resolve(dir,'_core/sketch.js')));const actual=new Set();for(const l of labs){let m=await import(pathToFileURL(resolve(dir,l.id+'.js')));if(typeof (m.mount||m.default)!=='function')throw Error(l.id+' mount absent');if(!l.legacy)actual.add(sketch(l.sketchFamily,l.id));}if(actual.size!==91)throw Error('Duplicate mathematical sketches: '+actual.size);console.log(JSON.stringify({moduleImports:labs.length,newDistinctSketches:actual.size}))"""
r=subprocess.run(['node','--input-type=module','-e',program,str(site/'edition/labs')],text=True,capture_output=True,check=True)
node=json.loads(r.stdout)
report={'registryCount':len(labs),'legacyCount':len(known),'newCount':len(labs)-len(known),'omittedDesignIndex':26,'uniqueIds':len(ids),'sectionHeadingMatches':len(heading_checks),'headingChecks':heading_checks,'moduleImports':node['moduleImports'],'newDistinctSketches':node['newDistinctSketches'],'coreLabAssets':sorted(helpers),'chapterModuleCount':len(chapters),'canonicalLabRoutes':len(labs),'hardcodedLabCount':False}
if args.out:args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({k:v for k,v in report.items() if k not in ['headingChecks','coreLabAssets']},ensure_ascii=True))
