import os

base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lst = []
with open(os.path.join(base, 'data', 'ep15_sample_150.txt'), encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if line:
            lst.append(line.split('\t')[0].strip())
names = {os.path.basename(p) for p in lst}
print('list entries:', len(lst), 'unique basenames:', len(names))
for eng in ['deepseek', 'hunyuan']:
    d = os.path.join(base, 'data', 'ep15_raw', eng)
    outs = {f[:-4] for f in os.listdir(d) if f.endswith('.txt')}
    missing = sorted(names - outs)
    extra = sorted(outs - names)
    print(eng, 'txt total:', len(outs), '| in-list:', len(outs & names),
          '| missing:', len(missing), missing[:20])
    print('   extra(out-of-list):', len(extra), extra[:15])
