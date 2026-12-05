# daily patrol: ep15 pilot progress check (read-only)
import os, json, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "data", "reference_samples")

targets = []
pool = {}
for src in ("omnidocbench_cn", "mdpbench", "xfund_zh"):
    gt = json.load(open(os.path.join(REF, src, "gt.json"), encoding="utf-8"))
    img_dir = os.path.join(REF, src, "images")
    names = [nm for nm in sorted(gt) if os.path.isfile(os.path.join(img_dir, nm))]
    pool[src] = len(names)
    n = 15
    if n >= len(names):
        picked = names
    else:
        step = len(names) / n
        picked = [names[int(i * step)] for i in range(n)]
    targets.extend((src, nm) for nm in picked)

print("pool per source:", pool, "total:", sum(pool.values()))
print("pilot target per engine:", len(targets))

for eng in ("deepseek", "hunyuan"):
    out = os.path.join(ROOT, "data", "ep15_raw", eng)
    files = [f for f in os.listdir(out) if f.endswith(".txt")]
    done = {f[:-4] for f in files if os.path.getsize(os.path.join(out, f)) > 0}
    empty = [f for f in files if os.path.getsize(os.path.join(out, f)) == 0]
    missing = [(s, nm) for s, nm in targets if nm not in done]
    extra = sorted(done - {nm for _, nm in targets})
    print(f"--- {eng}: txt={len(files)} done={len(done)} empty={len(empty)} missing={len(missing)}")
    for s, nm in missing:
        print("   MISSING:", s, nm)
    if extra:
        print("   EXTRA (not in 15x3 target, e.g. smoke):", extra)

fs = os.path.join(ROOT, "data", "full_sids.json")
if os.path.isfile(fs):
    d = json.load(open(fs, encoding="utf-8"))
    print("full_sids.json count:", len(d))

# recent batch_log activity
log = os.path.join(ROOT, "data", "ep15_results", "batch_log.jsonl")
rows = [json.loads(l) for l in open(log, encoding="utf-8") if l.strip()]
print("batch_log rows:", len(rows))
for eng in ("deepseek", "hunyuan"):
    rs = [r for r in rows if r["engine"] == eng]
    if rs:
        secs = [r["sec"] for r in rs[-5:]]
        last_ts = rs[-1]["ts"]
        age_min = (time.time() - last_ts) / 60
        print(f"{eng}: rows={len(rs)} last_ts_age_min={age_min:.0f} recent_sec={secs}")
