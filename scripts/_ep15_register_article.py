import hashlib, os, re, sqlite3
from datetime import datetime

MD = r'D:/data/articles/bench/a_20261205_ep15/draft.md'
DB = r'D:/work/content-ops/data/admin.db'

text = open(MD, encoding='utf-8').read()
assert text.startswith('---')
end = text.find('\n---', 3)
fm = {}
for line in text[3:end].splitlines():
    if ':' in line and not line.startswith((' ', '\t')):
        k, v = line.split(':', 1)
        fm[k.strip()] = v.strip().strip('"').strip("'")
body = text[end + 4:]

aid = fm['id']
assert aid == 'ocr_ep15', aid
words = len(re.sub(r'\s', '', body))
src_hash = hashlib.sha1(open(MD, 'rb').read()).hexdigest()
now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

con = sqlite3.connect(DB)
cur = con.cursor()
cols = [r[1] for r in cur.execute("PRAGMA table_info('articles')")]
print('columns:', cols)
row14 = cur.execute("SELECT * FROM articles WHERE id='ocr_ep14'").fetchone()
print('ocr_ep14 exists:', row14 is not None)

vals = {
    'id': aid,
    'title': fm['title'],
    'brand': fm.get('brand', ''),
    'md_path': MD,
    'cover_path': '',
    'subdir': 'bench',
    'status': fm.get('status', 'draft'),
    'source': 'import',
    'mp_media_id': '',
    'technique': row14[cols.index('technique')],
    'brief': fm.get('brief', ''),
    'scarcity': '0',
    'scarcity_note': '',
    'created_at': now,
    'updated_at': now,
    'series': fm.get('series', ''),
    'episode': fm.get('episode', ''),
    'issue': '',
    'review_level': '',
    'current_stage': '',
    'mode': 'auto',
    'words': words,
    'imported_at': now,
    'source_hash': src_hash,
}
assert set(vals) == set(cols), (set(cols) - set(vals), set(vals) - set(cols))

exists = cur.execute("SELECT id FROM articles WHERE id=?", (aid,)).fetchone()
if exists:
    print('already registered, skip insert:', exists)
else:
    sql = ("INSERT INTO articles(" + ','.join(cols) + ") VALUES (" +
           ','.join('?' for _ in cols) + ")")
    cur.execute(sql, [vals[c] for c in cols])
    con.commit()
    print('inserted:', aid)

back = cur.execute("SELECT id,title,brand,subdir,status,source,series,episode,words "
                   "FROM articles WHERE id=?", (aid,)).fetchone()
print('verify row:', back)
con.close()
