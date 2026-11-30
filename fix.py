import pathlib
p=pathlib.Path('app/ui/views/coach_view.py')
s=p.read_text(encoding='utf-8')
s=s.replace('SELECT email, subscription_status FROM users','SELECT email FROM users')
# force active_count simple
s=s.replace('active_count = sum(1 for r in rows if r["subscription_status"] in ["active", "trial"])','active_count = len(rows)')
s=s.replace("active_count = sum(1 for r in rows if r['subscription_status'] in ['active', 'trial'])",'active_count = len(rows)')
p.write_text(s,encoding='utf-8')
print('FIX OK')
