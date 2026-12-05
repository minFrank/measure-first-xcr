# -*- coding: utf-8 -*-
"""一次性检查：三个参考源 GT 结构（order/表格/页眉页脚 字段是否可用）。"""
import json, os

root = r'D:/work/ocr-realtest/data/reference_samples'

gt1 = json.load(open(os.path.join(root, 'omnidocbench_cn', 'gt.json'), encoding='utf-8'))
print('omnidocbench_cn gt.json: entries =', len(gt1))
k = sorted(gt1)[0]
print('sample key:', k, '| gt len:', len(gt1[k]))
print('gt preview:', repr(gt1[k][:100]))

odb = json.load(open(os.path.join(root, 'omnidocbench_cn', 'OmniDocBench.json'), encoding='utf-8'))
print('\nOmniDocBench.json: len', len(odb))
for e in odb:
    ip = e.get('page_info', {}).get('image_path', '')
    if os.path.basename(str(ip)) == k:
        print('matched image_path:', ip)
        pi = e.get('page_info', {})
        print('page_info keys:', list(pi.keys()))
        ld = e.get('layout_dets', [])
        print('layout_dets count:', len(ld))
        from collections import Counter
        types = Counter(d.get('type') for d in ld if isinstance(d, dict))
        print('types:', dict(types))
        for d in ld[:20]:
            if isinstance(d, dict):
                print('  det keys:', sorted(d.keys()), '| type:', d.get('type'), '| order:', d.get('order'),
                      '| text_type:', d.get('text_type'), '| anno_id:', d.get('anno_id'),
                      '| html?', bool(d.get('html')) , '| text len:', len(str(d.get('text') or '')))
        break

print('\n===== mdpbench =====')
gt2 = json.load(open(os.path.join(root, 'mdpbench', 'gt.json'), encoding='utf-8'))
print('mdpbench gt.json: entries =', len(gt2))
k2 = sorted(gt2)[0]
print('sample key:', k2, '| gt len:', len(gt2[k2]))
print('gt preview:', repr(gt2[k2][:100]))
meta2 = json.load(open(os.path.join(root, 'mdpbench', 'ref_meta.json'), encoding='utf-8'))
print('ref_meta keys:', list(meta2.keys())[:8] if isinstance(meta2, dict) else type(meta2))

print('\n===== xfund_zh =====')
gt3 = json.load(open(os.path.join(root, 'xfund_zh', 'gt.json'), encoding='utf-8'))
print('xfund_zh gt.json: entries =', len(gt3))
k3 = sorted(gt3)[0]
print('sample key:', k3, '| gt len:', len(gt3[k3]))
print('gt preview:', repr(gt3[k3][:150]))
lr = json.load(open(os.path.join(root, 'xfund_zh', 'labels_raw.json'), encoding='utf-8'))
print('labels_raw type:', type(lr), 'len:', len(lr))
item = lr[0] if isinstance(lr, list) else list(lr.values())[0]
print('item keys:', sorted(item.keys()))
