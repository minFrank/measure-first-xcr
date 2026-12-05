import json, os, statistics

ROOT = r'D:/work/ocr-realtest'
new = json.load(open(os.path.join(ROOT, 'data/ep15_results/merged_cer.json'), encoding='utf-8'))
old = json.load(open(os.path.join(ROOT, 'data/ep15_results/merged_cer_pre_tblnorm_fix.json'), encoding='utf-8'))

def stats(vals):
    cs = sorted(vals)
    return dict(n=len(cs), mean=round(statistics.mean(cs), 4),
                median=round(statistics.median(cs), 4),
                bad=sum(1 for c in cs if c > 0.2))

def scene_of(sid):
    p = os.path.join(ROOT, 'ocr-bench/samples', sid, 'meta.json')
    if not os.path.exists(p):
        return 'unknown'
    try:
        return json.load(open(p, encoding='utf-8')).get('scene') or 'unknown'
    except Exception:
        return 'unknown'

out = {'scope': 'ep15 stratified-150 run, main-library full-text GT only',
       'excluded_short_gt': [], 'engines': {}, 'paired': {}, 'buckets': {}}

keep = {}
for eng in ('deepseek', 'hunyuan'):
    allv = new[eng]
    short = sorted(s for s, r in allv.items() if r['gt_len'] < 20)
    out['excluded_short_gt'] = short
    vals = {s: r for s, r in allv.items() if r['gt_len'] >= 20}
    keep[eng] = vals
    st = stats([r['cer'] for r in vals.values()])
    tot_n = sum(r['gt_len'] for r in vals.values())
    tot_e = sum(r['cer'] * r['gt_len'] for r in vals.values())
    st['pooled'] = round(tot_e / tot_n, 4)
    out['engines'][eng] = st
    out['engines'][eng + '_all120'] = stats([r['cer'] for r in allv.values()])

common = sorted(set(keep['deepseek']) & set(keep['hunyuan']))
dw = [s for s in common if keep['deepseek'][s]['cer'] < keep['hunyuan'][s]['cer']]
hw = [s for s in common if keep['hunyuan'][s]['cer'] < keep['deepseek'][s]['cer']]
tie = [s for s in common if keep['hunyuan'][s]['cer'] == keep['deepseek'][s]['cer']]
out['paired'] = dict(n=len(common), deepseek_win=len(dw), hunyuan_win=len(hw), tie=len(tie))

buck = {}
for s in common:
    sc = scene_of(s)
    b = buck.setdefault(sc, {'samples': 0, 'deepseek': [], 'hunyuan': []})
    b['samples'] += 1
    b['deepseek'].append(keep['deepseek'][s]['cer'])
    b['hunyuan'].append(keep['hunyuan'][s]['cer'])
for sc, b in sorted(buck.items()):
    out['buckets'][sc] = dict(
        n=b['samples'],
        deepseek_mean=round(statistics.mean(b['deepseek']), 4),
        hunyuan_mean=round(statistics.mean(b['hunyuan']), 4),
        deepseek_median=round(statistics.median(b['deepseek']), 4),
        hunyuan_median=round(statistics.median(b['hunyuan']), 4))

# biggest corrections vs pre-fix score
deltas = []
for eng in ('deepseek', 'hunyuan'):
    for s, r in new[eng].items():
        if s in old.get(eng, {}):
            d = old[eng][s]['cer'] - r['cer']
            deltas.append((round(d, 4), eng, s, old[eng][s]['cer'], r['cer']))
deltas.sort(reverse=True)
out['top_corrections'] = [dict(delta=d, engine=e, sample=s, old=o, new=nv) for d, e, s, o, nv in deltas[:12]]

fp = os.path.join(ROOT, 'data/ep15_results/ep15_final_stats.json')
json.dump(out, open(fp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('excluded short GT:', out['excluded_short_gt'])
for eng in ('deepseek', 'hunyuan'):
    print(eng, out['engines'][eng], '| all120:', out['engines'][eng + '_all120'])
print('paired:', out['paired'])
for sc, b in out['buckets'].items():
    print(' bucket', sc, b)
print('top corrections:')
for d in out['top_corrections'][:8]:
    print('  ', d)
