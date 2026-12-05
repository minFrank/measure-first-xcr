import json, os, shutil, statistics

ROOT = r'D:/work/ocr-realtest'
OUT = os.path.join(ROOT, 'ocr-bench', 'ep15')
RES = os.path.join(ROOT, 'data', 'ep15_results')

# 1) refresh scoring artifacts into the archive dir (pre-fix copies kept in data/ep15_results)
for f in ('merged_cer.json', 'summary.json', 'ep15_final_stats.json'):
    shutil.copyfile(os.path.join(RES, f), os.path.join(OUT, f))

# 2) cells.json aggregate block (same shape, corrected numbers)
fs = json.load(open(os.path.join(RES, 'ep15_final_stats.json'), encoding='utf-8'))
cells = {
    'ep15': {
        'title': '\u56fd\u4ea7\u53cc\u65d7\u8230 OCR \u5bf9\u6bd4\uff08DeepSeek-OCR 2 vs HunyuanOCR 1.5\uff09',
        'sample': '\u5206\u5c42\u62bd\u6837 150 \u5f20 \u00d72 \u5f15\u64ce\uff08\u4e3b\u5e93\u5168\u6587 GT 120 \u5f20\u8ba1\u5206\uff0c\u5254\u9664 GT<20 \u5b57\u6781\u7aef 6 \u2192 \u4e3b\u8868 114\uff09',
        'method': 'cer-v1\uff1aCER=(S+D+I)/N \u5f52\u4e00\u5316\uff08\u53bb\u7a7a\u683c\u6807\u70b9\uff0c\u4fdd\u7559\u4e2d\u82f1\u6570\uff1b\u9884\u6d4b\u4fa7 html \u8868\u8f6c\u6587\u672c\uff09\uff0c\u6c60\u5316\u7edf\u8ba1',
        'deepseek': {
            'cer_median': fs['engines']['deepseek']['median'],
            'cer_mean': fs['engines']['deepseek']['mean'],
            'bad_cases': fs['engines']['deepseek']['bad'],
            'win': fs['paired']['deepseek_win'],
        },
        'hunyuan': {
            'cer_median': fs['engines']['hunyuan']['median'],
            'cer_mean': fs['engines']['hunyuan']['mean'],
            'bad_cases': fs['engines']['hunyuan']['bad'],
            'win': fs['paired']['hunyuan_win'],
        },
        'tie': fs['paired']['tie'],
        'winner': 'HunyuanOCR 1.5',
        'notes': ('\u7b80\u5355\u7248\u9762\uff08\u53d1\u7968/\u7b80\u5386/\u83dc\u5355/\u6d77\u62a5\uff09\u4e24\u5f15\u64ce\u63a5\u8fd1\u6ee1\u5206\uff1b'
                  '\u8d25\u4f8b\u96c6\u4e2d\u5728\u6cf0\u8bed\uff08\u5168\u9875/\u624b\u5199/\u6587\u672c\uff09\u4e0e\u62cd\u6444\u4ef6\u3001SROIE \u5c0f\u7968\uff0c'
                  '\u8868\u683c\u573a\u666f\u7ecf html \u8868\u8f6c\u6587\u672c\u4fee\u6b63\u540e DS 10.1%/HY 4.6%'),
    }
}
json.dump(cells, open(os.path.join(OUT, 'cells.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)

# 3) register samples: global meta.json episode_refs += ep15
listed = []
for line in open(os.path.join(ROOT, 'data', 'ep15_sample_150.txt'), encoding='utf-8'):
    line = line.strip()
    if line:
        p = line.split('\t')[0]
        if p.startswith('samples/'):
            listed.append(p.split('/', 1)[1])
updated = 0
for sid in listed:
    mp = os.path.join(ROOT, 'ocr-bench', 'samples', sid, 'meta.json')
    if not os.path.exists(mp):
        print('missing meta:', sid)
        continue
    raw = open(mp, encoding='utf-8').read()
    data = json.loads(raw)
    refs = data.get('episode_refs') or []
    if 'ep15' in refs:
        continue
    refs.append('ep15')
    data['episode_refs'] = refs
    s = json.dumps(data, ensure_ascii=False, indent=1)
    if '\r\n' in raw:
        s = s.replace('\n', '\r\n')
    with open(mp, 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    updated += 1
print('meta episode_refs updated:', updated, 'of', len(listed))
print('cells.json keys:', list(cells['ep15'].keys()))
