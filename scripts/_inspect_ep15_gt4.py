# -*- coding: utf-8 -*-
"""一次性检查4：poly 实际格式 + page_info height 对不对得上。"""
import json, os

src = r'data/reference_samples/omnidocbench_cn'
ann = json.load(open(os.path.join(src, 'OmniDocBench.json'), encoding='utf-8'))
gt1 = json.load(open(os.path.join(src, 'gt.json'), encoding='utf-8'))
k = sorted(gt1)[0]
for e in ann:
    if os.path.basename(str(e.get('page_info', {}).get('image_path', ''))) == k:
        pi = e['page_info']
        print('page_info height/width:', pi.get('height'), pi.get('width'))
        for d in e['layout_dets']:
            poly = d.get('poly')
            print('cat:', d.get('category_type'), '| order:', d.get('order'),
                  '| poly type:', type(poly).__name__,
                  '| poly[0]:', (poly[0] if poly else None),
                  '| text:', repr(str(d.get('text') or '')[:18]))
        break
