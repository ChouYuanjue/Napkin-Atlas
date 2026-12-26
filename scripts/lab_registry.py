"""Read the single browser registry without executing JavaScript."""
from pathlib import Path
import json,re
def read_labs(site):
    source=(Path(site)/'edition/labs/registry.js').read_text(encoding='utf8')
    match=re.search(r'export const labs = (\[.*?\]);',source,flags=re.S)
    if not match:raise ValueError('Invalid JSON-compatible Lab registry')
    labs=json.loads(match[1])
    ids=[x['id'] for x in labs]
    if len(ids)!=len(set(ids)) or not all(re.fullmatch('[a-z0-9-]+',i) for i in ids):raise ValueError('Duplicate or invalid Lab ID')
    return labs
