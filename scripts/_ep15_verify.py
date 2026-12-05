import json, os, sys, glob

ROOT = r'D:/work/ocr-realtest'
sys.path.insert(0, ROOT)
import app.readers as rd

from pathlib import Path
eps = rd.episode_dirs(Path(ROOT))
print('episode dirs:', [p.name for p in eps])
for p in eps:
    if p.name == 'ep15':
        ep, err = rd.load_episode(p)
        print('episode loaded:', ep is not None, err, 'counts:', ep.get('counts'))
        dig = rd.cells_digest(p)
        print('cells total:', dig['total'], 'status:', dig['status'], 'engines:', dig['engines'])
        print('fails_total:', dig['fails_total'])

n = 0
for mp in glob.glob(os.path.join(ROOT, 'ocr-bench', 'samples', '*', 'meta.json')):
    d = json.load(open(mp, encoding='utf-8'))
    if 'ep15' in (d.get('episode_refs') or []):
        n += 1
print('samples with ep15 ref:', n)

out = os.path.join(ROOT, 'ocr-bench', 'ep15')
print('ep15 files:', sorted(os.listdir(out)))
print('cells dir count:', len(os.listdir(os.path.join(out, 'cells'))))
