"""Build verified prototype boundary data directly from balanced original LaTeX arguments.

Usage: python scripts/reader_prototypes.py PATH_TO_UPSTREAM PANDOC_EXE
Reads the existing audited corpus, emits only boundary data, never rewrites the TeX or
rendered mathematics. Each prefix must match actual HTML after normalizing whitespace.
"""
import json,re,subprocess,sys
from pathlib import Path
from lxml import html
root=Path(__file__).resolve().parents[1];source=Path(sys.argv[1]);pandoc=sys.argv[2]
report=json.loads((root/'site/semantic/report.json').read_text(encoding='utf8'))
def uncomment(s):return re.sub(r'(?<!\\)%[^\n]*','',s)
def group(s,p,open='{',close='}'):
 assert s[p]==open
 depth=1; i=p+1; braces=0
 while i<len(s):
  q=s[i]
  if q=='\\':i+=2;continue
  if open=='[':
   if q=='{':braces+=1
   if q=='}':braces-=1
  if not braces:
   if q==open:depth+=1
   elif q==close:
    depth-=1
    if depth==0:return s[p+1:i],i+1
  i+=1
 raise ValueError('Unclosed TeX group')
# Use exactly the original compiler's equation macro declarations.
compiler=(root/'scripts/build_semantic.py').read_text(encoding='utf8')
namespace={'re':re,'group':group,'skip':lambda s,i:i+re.match(r'\s*',s[i:]).end()}
exec(compiler[compiler.index('def extract_macros'):compiler.index('prelude=extract_macros')],namespace)
prelude=namespace['extract_macros'](uncomment((source/'tex/macros.tex').read_text(encoding='utf8')))
prelude+=compiler.split("prelude=extract_macros",1)[1].split("r'''",1)[1].split("'''",1)[0]
def flatten(x):
 if x.tag in ('math','img'):return '\ufffc'
 return (x.text or '')+''.join(flatten(c)+(c.tail or '') for c in x)
def norm(s):return re.sub(r'\s+',' ',s).strip()
entries=[];requests=[]
for c in report['chapters']:
 if not c.get('source'):continue
 n=c['n'];body=uncomment((source/c['source']).read_text(encoding='utf8')).split(r'\endinput',1)[0]
 args=[];with_bs=r'\\prototype\s*(?=\{)'
 for m in re.finditer(with_bs,body):
  a,b=group(body,m.end());args.append(a)
 if not args:continue
 doc=html.fragment_fromstring((root/f'site/semantic/ch-{n}.fragment.html').read_text(encoding='utf8'),create_parent='div')
 actual=[p for p in doc.xpath('.//p') if len(p) and p[0].tag=='strong' and p[0].text_content().strip().startswith('Prototypical example:')]
 if len(args)!=len(actual):raise RuntimeError((n,'prototype count',len(args),len(actual)))
 for i,(a,p) in enumerate(zip(args,actual)):
  idx=len(entries);entries.append((n,i,norm(flatten(p))));requests.append(r'\textbf{NapkinBoundary'+str(idx)+r'}'+'\n\n'+r'\textbf{Prototypical example: } '+a+'\n\n')
data=subprocess.run([pandoc,'--from=latex','--to=html5','--mathml','--wrap=none'],input=(prelude+'\n\n'+''.join(requests)).encode(),capture_output=True,check=True).stdout.decode()
doc=html.fragment_fromstring(data,create_parent='div');expected={};idx=None
for p in doc:
 label=p.text_content().strip();m=re.fullmatch(r'NapkinBoundary(\d+)',label)
 if m:idx=int(m[1]);expected[idx]=[]
 elif idx is not None:expected[idx].append(norm(flatten(p)))
anchors=json.loads((root/'site/semantic/anchor-index.json').read_text(encoding='utf8'))
out={};unmatched=[]
for idx,(n,i,orig) in enumerate(entries):
 prefix=norm(' '.join(expected[idx]))
 prefix=re.sub(r'\[([^\[\]]+:[^\[\]]+)\]',lambda m: anchors.get(m[1],{}).get('title') or m[0],prefix)
 if not prefix or not orig.startswith(prefix):
  unmatched.append((n,i,prefix[:180],orig[:180]));continue
 if orig!=prefix:
  out.setdefault(str(n),{})[str(i)]=prefix
if unmatched:
 for row in unmatched:print(row)
 raise SystemExit('Unmatched prototype boundaries: '+str(len(unmatched)))
dest=root/'site/edition/reader-source/prototype-boundaries.json'
dest.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')),encoding='utf8')
print(f'{len(entries)} balanced source arguments verified; {sum(map(len,out.values()))} exact prose splits; 0 unmatched')
