import json, re, statistics, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
txt = open(f'{ROOT}/data/ep15_results/pilot_score_raw.txt', encoding='utf-8').read()
lines = txt.splitlines()
rows = {'deepseek': {}, 'hunyuan': {}}
header = {}
cur = None
for ln in lines:
    m = re.match(r'\[(\w+)\s+raw\s+\] CER宏均=([\d.]+)\s+微均=([\d.]+)\s+\(S=(\d+) D=(\d+) I=(\d+) N=(\d+)\)\s+n=(\d+)', ln)
    if m:
        cur = m.group(1)
        header[cur] = dict(macro=float(m.group(2)), micro=float(m.group(3)), S=int(m.group(4)), D=int(m.group(5)), I=int(m.group(6)), N=int(m.group(7)), n=int(m.group(8)))
        continue
    m = re.match(r'\s+(\S+)\s+CER=([\d.]+)\s+S/D/I/N=(\d+)/(\d+)/(\d+)/(\d+)', ln)
    if m and cur:
        rows[cur][m.group(1)] = dict(cer=float(m.group(2)), S=int(m.group(3)), D=int(m.group(4)), I=int(m.group(5)), N=int(m.group(6)))

src_of = {}
for src in ('omnidocbench_cn', 'mdpbench', 'xfund_zh'):
    gt = json.load(open(f'{ROOT}/data/reference_samples/{src}/gt_v2_full.json', encoding='utf-8'))
    for nm in gt:
        src_of[nm] = src

out = {'header': header, 'per_engine': {}}
for e in ('deepseek', 'hunyuan'):
    vals = {nm: r['cer'] for nm, r in rows[e].items()}
    cs = list(vals.values())
    out['per_engine'][e] = dict(
        n=len(cs),
        mean=round(statistics.mean(cs), 4),
        median=round(statistics.median(cs), 4),
        fail20=sum(1 for c in cs if c > 0.20),
        mx=round(max(cs), 4), mn=round(min(cs), 4))
    by_src = {}
    for nm, c in vals.items():
        by_src.setdefault(src_of.get(nm, '?'), []).append(c)
    out['per_engine'][e]['by_src'] = {s: dict(n=len(v), mean=round(statistics.mean(v), 4), median=round(statistics.median(v), 4), fail20=sum(1 for c in v if c > 0.20)) for s, v in sorted(by_src.items())}
    out['per_engine'][e]['worst'] = [[nm, v] for nm, v in sorted(vals.items(), key=lambda kv: -kv[1])[:6]]

pairs = set(rows['deepseek']) & set(rows['hunyuan'])
wins = {'deepseek': 0, 'hunyuan': 0, 'tie': 0}
for nm in pairs:
    a, b = rows['deepseek'][nm]['cer'], rows['hunyuan'][nm]['cer']
    if abs(a - b) < 1e-9: wins['tie'] += 1
    elif a < b: wins['deepseek'] += 1
    else: wins['hunyuan'] += 1
out['paired'] = dict(n=len(pairs), **wins)
out['both_fail20'] = sorted([nm for nm in pairs if rows['deepseek'][nm]['cer'] > 0.2 and rows['hunyuan'][nm]['cer'] > 0.2])
json.dump(out, open(f'{ROOT}/data/ep15_results/pilot_report_stats.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
