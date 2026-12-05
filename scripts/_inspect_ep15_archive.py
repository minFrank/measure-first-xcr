import json, os

base = r'D:/work/ocr-realtest'
for p in ['ocr-bench/ep15/merged_cer.json', 'ocr-bench/ep15/summary.json',
          'ocr-bench/ep15/cells.json', 'ocr-bench/ep15/samples_registry.json',
          'ocr-bench/ep15/articles.json']:
    fp = os.path.join(base, p)
    d = json.load(open(fp, encoding='utf-8'))
    print('==', p)
    if isinstance(d, dict):
        for k, v in list(d.items())[:8]:
            if isinstance(v, dict):
                print('  ', k, '-> dict keys:', len(v), list(v)[:5])
            elif isinstance(v, list):
                print('  ', k, '-> list len:', len(v), str(v[:2])[:150])
            else:
                print('  ', k, '->', str(v)[:150])
    elif isinstance(d, list):
        print('  list len:', len(d))
        print('  first:', json.dumps(d[0], ensure_ascii=False)[:300] if d else '')
