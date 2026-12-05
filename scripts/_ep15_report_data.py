import json, os, statistics

ROOT = r'D:/work/ocr-realtest'
merged = json.load(open(os.path.join(ROOT, 'data/ep15_results/merged_cer.json'), encoding='utf-8'))
fs = json.load(open(os.path.join(ROOT, 'data/ep15_results/ep15_final_stats.json'), encoding='utf-8'))

def scene_of(sid):
    p = os.path.join(ROOT, 'ocr-bench/samples', sid, 'meta.json')
    if not os.path.exists(p):
        return 'unknown'
    return json.load(open(p, encoding='utf-8')).get('scene') or 'unknown'

keep = {e: {s: r for s, r in merged[e].items() if r['gt_len'] >= 20} for e in ('deepseek', 'hunyuan')}

buck = {}
for s in sorted(keep['deepseek']):
    sc = scene_of(s)
    buck.setdefault(sc, []).append(s)

print('== bucket membership (n=114)')
for sc, members in sorted(buck.items()):
    ds = [keep['deepseek'][s]['cer'] for s in members]
    hy = [keep['hunyuan'][s]['cer'] for s in members]
    print(sc, len(members), 'ds_mean=%.4f hy_mean=%.4f' % (statistics.mean(ds), statistics.mean(hy)))
    if sc in ('doc', 'shot', 'hand', 'invoice'):
        for s in members:
            print('   ', s, 'ds=%.3f hy=%.3f' % (keep['deepseek'][s]['cer'], keep['hunyuan'][s]['cer']))

print('== top bad cases (headline n=114)')
for eng in ('deepseek', 'hunyuan'):
    rows = sorted(keep[eng].items(), key=lambda kv: -kv[1]['cer'])[:10]
    print(eng, [(s, r['cer']) for s, r in rows])

print('== distribution')
for eng in ('deepseek', 'hunyuan'):
    cs = [r['cer'] for r in keep[eng].values()]
    le5 = sum(1 for c in cs if c <= 0.05)
    gt50 = sum(1 for c in cs if c > 0.5)
    print(eng, 'le0.05:', le5, 'gt0.5:', gt50, 'of', len(cs))
