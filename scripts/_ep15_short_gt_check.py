import json, os

ROOT = r'D:/work/ocr-realtest'
new = json.load(open(os.path.join(ROOT, 'data/ep15_results/merged_cer.json'), encoding='utf-8'))
old = json.load(open(os.path.join(ROOT, 'data/ep15_results/merged_cer_pre_tblnorm_fix.json'), encoding='utf-8'))
short = ['iam_test_0_011', 'iam_test_0_013', 'iam_test_20_034',
         'thai_finegrained_0006', 'thai_finegrained_0007', 'thai_finegrained_0008']
for s in short:
    line = [s]
    for eng in ('deepseek', 'hunyuan'):
        line.append('%s gt_len=%s old=%s new=%s' % (
            eng[:2], new[eng][s]['gt_len'], old[eng][s]['cer'], new[eng][s]['cer']))
    print(' | '.join(line))
