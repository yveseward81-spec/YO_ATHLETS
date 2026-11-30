import pathlib
p=pathlib.Path('app/ui/views/coach_view.py')
code=p.read_text(encoding='utf-8')

# Remplace la fonction load_admin_data entière par une version safe
old_start=code.find('def load_admin_data')
if old_start!=-1:
    # on coupe jusqu'à la prochaine def
    next_def=code.find('\n    def ', old_start+20)
    safe_func='''
    def load_admin_data(self):
        try:
            import sqlite3
            conn=sqlite3.connect(self.db_path)
            cur=conn.cursor()
            cur.execute("SELECT email FROM users")
            rows=cur.fetchall()
            active_count=len(rows)
            # update UI if exists
            if hasattr(self, 'total_users_label'):
                self.total_users_label.setText(str(len(rows)))
            if hasattr(self, 'active_users_label'):
                self.active_users_label.setText(str(active_count))
            conn.close()
        except Exception as e:
            print(f"[coach_view] load_admin_data skipped: {e}")
'''
    code=code[:old_start]+safe_func+code[next_def:]
    p.write_text(code, encoding='utf-8')
    print('RESTORED + SAFE PATCH OK')
else:
    print('def not found')
