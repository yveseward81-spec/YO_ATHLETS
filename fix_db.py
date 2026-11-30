import pathlib, sqlite3
for db_path in pathlib.Path('.').rglob('*.db'):
    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute('ALTER TABLE athletes ADD COLUMN current_cycle_id INTEGER')
        conn.commit()
        conn.close()
        print(f'OK {db_path}')
    except Exception as e:
        print(f'SKIP {db_path}')
print('DONE')
