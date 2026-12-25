from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import tarfile
root=Path(__file__).resolve().parents[1]; dest=root/'site/downloads';dest.mkdir(exist_ok=True)
files=[f for d in ['site','scripts','docs'] for f in (root/d).rglob('*') if f.is_file() and dest not in f.parents and '__pycache__' not in f.parts]
files += [root/n for n in ['README.md','LICENSE','serve.py','Dockerfile']]
with ZipFile(dest/'napkin-atlas.zip','w',ZIP_DEFLATED,compresslevel=5) as z:
    for f in sorted(files):z.write(f,'NapkinAtlas/'+f.relative_to(root).as_posix())
print('Portable ZIP ready:',dest/'napkin-atlas.zip')