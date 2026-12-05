import json, os, re, sys
sys.path.insert(0, r'D:/work/ocr-realtest/scripts')
import importlib.util
spec = importlib.util.spec_from_file_location('score_ep15', r'D:/work/ocr-realtest/scripts/score_ep15.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

ROOT = r'D:/work/ocr-realtest'
merged = json.load(open(os.path.join(ROOT, 'ocr-bench/ep15/merged_cer.json'), encoding='utf-8'))

def html_table_to_text(html):
    rows = re.findall(r'<tr[^>]*>(.*?)</tr>', html, flags=re.S | re.I)
    out_rows = []
    for r in rows:
        cells = re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', r, flags=re.S | re.I)
        vals = []
        for c in cells:
            c = re.sub(r'<br\s*/?>', ' ', c, flags=re.I)
            c = re.sub(r'<[^>]+>', '', c)
            vals.append(re.sub(r'\s+', ' ', c).strip())
        if vals:
            out_rows.append(' | '.join(vals))
    return '\n'.join(out_rows)

def table_norm(pred):
    if not re.search(r'<t[dhr]', pred, flags=re.I):
        return pred
    out = []
    pos = 0
    for mt in re.finditer(r'<table[^>]*>(.*?)</table>', pred, flags=re.S | re.I):
        out.append(pred[pos:mt.start()])
        out.append(html_table_to_text(mt.group(1)))
        pos = mt.end()
    out.append(pred[pos:])
    return ''.join(out)

rawdir = os.path.join(ROOT, 'data/ep15_raw/hunyuan')
checked = 0
for nm in sorted(os.listdir(rawdir)):
    if not nm.endswith('.txt'):
        continue
    sid = nm[:-4]
    if sid not in merged['hunyuan']:
        continue
    pred = open(os.path.join(rawdir, nm), encoding='utf-8', errors='ignore').read()
    if not re.search(r'<t[dhr]', pred, flags=re.I):
        continue
    gt = m.find_gt(sid)
    if not gt:
        continue
    c_raw = round(m.cer(gt, pred), 4)
    c_norm = round(m.cer(gt, table_norm(pred)), 4)
    stored = merged['hunyuan'][sid]['cer']
    print(sid, 'stored=', stored, 'recomputed_raw=', c_raw, 'recomputed_tblnorm=', c_norm)
    checked += 1
    if checked >= 8:
        break
print('checked', checked)
