import sqlite3

db = r'D:/work/content-ops/data/admin.db'
con = sqlite3.connect(db)
cur = con.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in cur.fetchall()]
print('tables:', tables)
for t in tables:
    if 'articl' in t.lower():
        cur.execute(f'PRAGMA table_info({t})')
        cols = [r[1] for r in cur.fetchall()]
        print('==', t, 'cols:', cols)
        cur.execute(f'SELECT * FROM {t} ORDER BY rowid DESC LIMIT 5')
        for row in cur.fetchall():
            print('  ', [str(v)[:40] for v in row])
con.close()
