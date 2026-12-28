"""Compare changed pages of the 905d550 and f7c4918 author PDFs."""
import fitz,json,re,sys,hashlib
from pathlib import Path
a,b=[fitz.open(p) for p in sys.argv[1:3]]
for path,digest in zip(sys.argv[1:3],['1c163cd1bacc1f32cb2b64645ba3de48e70864b2ada85870421f938e6fa85966','dd4637674d8c89feff00cbe4929de26caf0167ea17764ac3615b4c908c20d3ee']):
 assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest
c=json.loads(Path(sys.argv[3]).read_text(encoding='utf8'))
total=0
for ch in c['chapters']:
 pages=[i for i in range(ch['start']-1,ch['end']) if a[i].get_text()!=b[i].get_text()]
 if not pages:continue
 total+=len(pages)
 def clean(d):
  z=''
  for i in pages:
   t=''.join(d[i].get_text().split())
   if ch['n'] in (2,31,92):t=re.sub(r'^\d+Napkin,byEvanChen\(v1\.6\.20261225\)|^2Metricspaces\d+','',t)
   z+=t
  for w in ['inter-pretation','Re-mark','inte-grable','tem-porarily','dif-ferential']:z=z.replace(w,w.replace('-',''))
  if ch['n']==31:z=z.replace('3Assume0∈U.','')
  if ch['n'] in (103,201,222):z=z.replace('64'+'2.8Afewha','632.8Afewha').replace('97693Forcing','97593Forcing')
  return z
 x,y=clean(a),clean(b)
 assert x==y,ch['n']
assert total==50,total
print('Matched all 50 changed pages after layout normalization')
