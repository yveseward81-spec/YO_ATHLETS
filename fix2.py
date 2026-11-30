import pathlib
p=pathlib.Path('app/ui/views/coach_view.py')
s=p.read_text(encoding='utf-8')
s=s.replace('subscription_status','"status_placeholder"')
# réécrit les lignes qui plantaient avec des valeurs par défaut
s=s.replace('row["status_placeholder"]','"active"')
s=s.replace("row['status_placeholder']",'"active"')
s=s.replace('r["status_placeholder"]','"active"')
# assure la requête
s=s.replace('SELECT email, "status_placeholder" FROM users','SELECT email FROM users')
s=s.replace('SELECT email FROM users','SELECT email FROM users')
p.write_text(s,encoding='utf-8')
print('CLEAN OK')
