# -*- coding: utf-8 -*-
"""一次性检查3：raw 文件换行形态 + ep14 判分产物形状。"""
import json, os

p1 = r'data/ep15_raw/deepseek/eastmoney_db7967d371df6e4fb5850f3583fcf255c2ed8ef153e11aa38e0bd020b65f13ac.pdf_1.jpg.txt'
d = open(p1, 'rb').read()
print('DS bytes', len(d), 'has_CR', b'\r' in d, 'crlf', d.count(b'\r\n'), 'lf', d.count(b'\n'))
p2 = p1.replace('deepseek', 'hunyuan')
d2 = open(p2, 'rb').read()
print('HY bytes', len(d2), 'has_CR', b'\r' in d2, 'crlf', d2.count(b'\r\n'), 'lf', d2.count(b'\n'))

mp = r'data/merged_cer.json'
if os.path.exists(mp):
    d3 = json.load(open(mp, encoding='utf-8'))
    print('merged_cer type', type(d3))
    s = json.dumps(d3, ensure_ascii=False)
    print('preview:', s[:400])

# ep14 gt sample shape
import glob
gts = glob.glob(r'ocr-bench/samples/*/gt.txt')
print('ep14-style gt.txt count:', len(gts))
if gts:
    t = open(gts[0], encoding='utf-8').read()
    print('sample gt.txt len:', len(t), 'has_CR:', '\r' in t, 'newlines:', t.count('\n'))
