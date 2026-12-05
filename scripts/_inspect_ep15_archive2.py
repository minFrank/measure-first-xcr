import json, os

base = r'D:/work/ocr-realtest'
for p in ['ocr-bench/ep15/cells.json', 'ocr-bench/ep15/samples_registry.json', 'ocr-bench/ep15/articles.json']:
    fp = os.path.join(base, p)
    txt = open(fp, encoding='utf-8').read()
    print('====', p, len(txt), 'bytes')
    print(txt[:1500])
    print('...')
