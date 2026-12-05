# -*- coding: utf-8 -*-
"""一次性检查2：omnidocbench 字段语义 + xfund labels_raw 结构 + ep14 既有产物口径。"""
import json, os
from collections import Counter

root = r'D:/work/ocr-realtest/data/reference_samples'
odb = json.load(open(os.path.join(root, 'omnidocbench_cn', 'OmniDocBench.json'), encoding='utf-8'))

cat = Counter(); att = Counter(); ign = Counter(); order_none = Counter()
tbl_status = Counter()
for e in odb:
    ip = os.path.basename(str(e.get('page_info', {}).get('image_path', '')))
    for d in e.get('layout_dets', []):
        if not isinstance(d, dict):
            continue
        cat[d.get('category_type')] += 1
        att[str(d.get('attribute'))] += 1
        ign[d.get('ignore')] += 1
        if d.get('order') is None:
            order_none[(d.get('category_type'), str(d.get('attribute')))] += 1
        if d.get('html'):
            tbl_status[d.get('table_edit_status')] += 1
print('category_type:', dict(cat))
print('attribute:', dict(att))
print('ignore:', dict(ign))
print('order=None (cat, attr):', dict(order_none))
print('table_edit_status:', dict(tbl_status))

# on sample page: what do order=None blocks contain? what's in attribute?
k = sorted(json.load(open(os.path.join(root, 'omnidocbench_cn', 'gt.json'), encoding='utf-8')))[0]
for e in odb:
    if os.path.basename(str(e.get('page_info', {}).get('image_path', ''))) == k:
        for d in e.get('layout_dets', []):
            if d.get('order') is None:
                print('order=None item: attr=', d.get('attribute'), 'text=', repr(str(d.get('text') or '')[:40]), 'ignore=', d.get('ignore'))
        # sample table html
        for d in e.get('layout_dets', []):
            if d.get('html'):
                h = d['html']
                print('table html len:', len(h), 'preview:', repr(h[:200]))
                break
        break

print('\n===== xfund labels_raw =====')
lr = json.load(open(os.path.join(root, 'xfund_zh', 'labels_raw.json'), encoding='utf-8'))
item = lr[list(lr)[0]]
print('per-file value type:', type(item), 'len:', len(item))
print('first element:', json.dumps(item[0], ensure_ascii=False)[:300])
kinds = Counter()
for f in lr:
    for el in lr[f]:
        kinds[el.get('kind')] += 1
print('kinds:', dict(kinds))
