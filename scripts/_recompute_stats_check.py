import json, os, statistics

ROOT = r'D:/work/ocr-realtest'
merged = json.load(open(os.path.join(ROOT, 'ocr-bench/ep15/merged_cer.json'), encoding='utf-8'))

def stats(vals):
    cs = sorted(vals)
    return dict(n=len(cs), mean=round(statistics.mean(cs), 4),
                median=round(statistics.median(cs), 4),
                bad=sum(1 for c in cs if c > 0.2))

for label, thr in [('all', 0), ('gt>=20', 20), ('gt>=10', 10)]:
    print('==', label)
    keep = {}
    for eng in ('deepseek', 'hunyuan'):
        vals = {s: r for s, r in merged[eng].items() if r['gt_len'] >= thr}
        keep[eng] = vals
        print(' ', eng, stats([r['cer'] for r in vals.values()]))
    common = sorted(set(keep['deepseek']) & set(keep['hunyuan']))
    dw = sum(1 for s in common if keep['deepseek'][s]['cer'] < keep['hunyuan'][s]['cer'])
    hw = sum(1 for s in common if keep['hunyuan'][s]['cer'] < keep['deepseek'][s]['cer'])
    tie = len(common) - dw - hw
    print('  pairs:', len(common), 'ds_win:', dw, 'hy_win:', hw, 'tie:', tie)

# distribution of gt_len to see short-gt counts
gl = sorted(r['gt_len'] for r in merged['deepseek'].values())
print('gt_len min 10:', gl[:10])
