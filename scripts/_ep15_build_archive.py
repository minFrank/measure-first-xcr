import json, os, hashlib, importlib.util

ROOT = r'D:/work/ocr-realtest'
RAW = os.path.join(ROOT, 'data', 'ep15_raw')
REF = os.path.join(ROOT, 'data', 'reference_samples')
OUT = os.path.join(ROOT, 'ocr-bench', 'ep15')
RES = os.path.join(ROOT, 'data', 'ep15_results')
LIST = os.path.join(ROOT, 'data', 'ep15_sample_150.txt')

spec = importlib.util.spec_from_file_location('score_ep15', os.path.join(ROOT, 'scripts', 'score_ep15.py'))
sc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sc)

merged = json.load(open(os.path.join(RES, 'merged_cer.json'), encoding='utf-8'))
final_stats = json.load(open(os.path.join(RES, 'ep15_final_stats.json'), encoding='utf-8'))

# batch wall times
wall = {}
for line in open(os.path.join(RES, 'batch_log.jsonl'), encoding='utf-8'):
    line = line.strip()
    if not line:
        continue
    d = json.loads(line)
    wall[(d['engine'], d['name'])] = d['sec']

entries = []
for line in open(LIST, encoding='utf-8'):
    line = line.strip()
    if not line:
        continue
    path, label = line.split('\t')
    if path.startswith('samples/'):
        kind, sid, src = 'main', path.split('/', 1)[1], 'ocr-bench/samples'
    else:
        parts = path.split('/')
        kind, sid, src = 'ref', parts[-1], parts[0]
    entries.append(dict(kind=kind, sid=sid, src=src, path=path, label=label))

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()

# engine alias: raw dir name -> canonical model id
ENGINES = [('deepseek', 'deepseek_vl_v2', 'DeepSeek-OCR 2'),
           ('hunyuan', 'hunyuan_vl', 'HunyuanOCR 1.5')]

cells_dir = os.path.join(OUT, 'cells')
os.makedirs(cells_dir, exist_ok=True)
n_cells = 0
no_gt = set()
scored = 0
for e in entries:
    for raw_name, model_id, display in ENGINES:
        out_txt = os.path.join(RAW, raw_name, e['sid'] + '.txt')
        pred_raw = open(out_txt, encoding='utf-8', errors='ignore').read()
        pred = sc.table_norm_pred(pred_raw)
        row = merged[raw_name].get(e['sid'])
        if e['kind'] == 'main':
            img = os.path.join(ROOT, 'ocr-bench', 'samples', e['sid'], 'img.png')
            meta_p = os.path.join(ROOT, 'ocr-bench', 'samples', e['sid'], 'meta.json')
            meta = json.load(open(meta_p, encoding='utf-8')) if os.path.exists(meta_p) else {}
            in_sha = meta.get('sha256') or (sha256_file(img) if os.path.exists(img) else None)
            gt_p = os.path.join(ROOT, 'ocr-bench', 'samples', e['sid'], 'gt.txt')
            gt_hash = sha256_file(gt_p) if os.path.exists(gt_p) else None
            if not os.path.exists(gt_p):
                no_gt.add(e['sid'])
        else:
            img = os.path.join(REF, e['path'])
            in_sha = sha256_file(img) if os.path.exists(img) else None
            gt_hash = None
        hyp_len = len(sc.normalize(pred))
        cell = {
            'schema': 6,
            'run_id': 'ep15',
            'cell_key': e['sid'] + '__' + model_id,
            'engine': model_id,
            'engine_display': display,
            'layer': None,
            'sample_id': e['sid'],
            'set': 'EP15' if e['kind'] == 'main' else 'EP15-ref',
            'source_group': e['src'],
            'input': {'kind': 'image', 'sha256': in_sha, 'page_no': 1, 'dpi': None},
            'fingerprint': {
                'git': 'HEAD',
                'weights_sha': None,
                'deps': None,
                'config_hash': 'ep15-run-2026-12-03',
                'extract_v': 'cer-v1+tblnorm@2026-12-05',
                'gt_v': 'main-lib-gt.txt',
                'gt_hash': gt_hash,
                'sample_sha': in_sha,
                'engine_version': 'see EPISODE.json engines',
                'host_manifest_id': 'host-1',
                'seed': 0,
                'order': 0,
            },
            'target_valid': 1,
            'max_attempts': 1,
            'status': 'complete',
            'err': None,
            'err_kind': None,
            'n_attempt': 1,
            'n_valid': 1,
            'n_fail': 0,
            'wall_median': wall.get((raw_name, e['sid'])),
            'cer_median': row['cer'] if row else None,
            'gt_len': row['gt_len'] if row else None,
            'hyp_len': hyp_len,
            'cell_success_rate': 1.0,
            'trunc_rate': None,
            'unstable': None,
            'reps': [],
            'raw_output': 'data/ep15_raw/%s/%s.txt' % (raw_name, e['sid']),
        }
        if row is None:
            cell['score_note'] = ('ref-copy or no full-text GT: excluded from CER '
                                  '(main-library full-text GT only)')
        fp = os.path.join(cells_dir, cell['cell_key'] + '.json')
        json.dump(cell, open(fp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        n_cells += 1
        if row:
            scored += 1

print('cells written:', n_cells, 'scored rows:', scored // 2, 'no_gt:', sorted(no_gt))

# EPISODE.json
src_sha = sha256_file(os.path.join(RES, 'merged_cer.json'))
main_ids = [e['sid'] for e in entries if e['kind'] == 'main']
ref_entries = [e for e in entries if e['kind'] == 'ref']
episode = {
    'episode': 'ep15',
    'date': '2026-12-05',
    'title': 'ep15 双旗舰 OCR（DeepSeek-OCR 2 / HunyuanOCR 1.5）分层抽样 150',
    'code_git': 'HEAD',
    'spec_version': 'V6d',
    'criteria_ref': 'cer-v1@1',
    'models_dir': 'D:/models/models/ocr/ep15-cn/',
    'prompt_mode': 'plain',
    'engines': {
        'deepseek_vl_v2': {'display': 'DeepSeek-OCR 2', 'raw_dir': 'data/ep15_raw/deepseek'},
        'hunyuan_vl': {'display': 'HunyuanOCR 1.5', 'raw_dir': 'data/ep15_raw/hunyuan'},
    },
    'counts': {
        'cells': n_cells,
        'engines': 2,
        'samples': len(entries),
        'main_library': len(main_ids),
        'ref_copies': len(ref_entries),
        'scored_gt': len(merged['deepseek']),
        'headline_n': final_stats['engines']['deepseek']['n'],
        'excluded_gt_short': final_stats['excluded_short_gt'],
        'no_gt': sorted(no_gt),
    },
    'source': {
        'file': 'data/ep15_results/merged_cer.json',
        'sha256': src_sha,
        'list': 'data/ep15_sample_150.txt',
    },
    'notes': [
        'scoring: CER=(S+D+I)/N, normalize=asr-tn-v1 (strip whitespace+punctuation incl pipe), pred-side html tables converted to text (decision 2026-12-02)',
        'CER covers main-library full-text GT only; ref copies (22) have no full-text GT in the library and are excluded from CER (outputs archived, coverage 22/22)',
        'summary headline excludes short GT (<20 normalized chars, 6 samples); per-sample values keep all 120',
        'full run 623x2 NOT started - waiting for user approval of the pilot report',
    ],
}
json.dump(episode, open(os.path.join(OUT, 'EPISODE.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# samples registry
ref_names = []
for e in ref_entries:
    ref_names.append({'name': e['sid'], 'source': e['src'], 'path': 'data/reference_samples/' + e['path']})
registry = {
    'ep15': {
        'sample_count': len(entries),
        'samples': main_ids,
        'ref_copies': ref_names,
        'scored_main_gt': len(merged['deepseek']),
        'excluded_short_gt': final_stats['excluded_short_gt'],
        'no_gt': sorted(no_gt),
        'note': 'main library samples registered in ocr-bench/samples (episode_refs += ep15); ref copies stay in data/reference_samples (no license for redistribution)',
    }
}
json.dump(registry, open(os.path.join(OUT, 'samples_registry.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

print('episode counts:', episode['counts'])
print('registry: main', len(main_ids), 'ref', len(ref_names))
