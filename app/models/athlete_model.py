import sqlite3
DB="yo_athlets.db"
def get_conn():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init_db_v1():
    conn=get_conn(); cur=conn.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS assigned_cycles (id INTEGER PRIMARY KEY, athlete_email TEXT, cycle_id TEXT, cycle_name TEXT, status TEXT DEFAULT 'active')")
    cur.execute("CREATE TABLE IF NOT EXISTS completed_sessions (id INTEGER PRIMARY KEY, athlete_email TEXT, cycle_id TEXT, xp_gained INTEGER DEFAULT 50)")
    conn.commit(); conn.close()
def get_or_create_athlete(email):
    conn=get_conn(); cur=conn.cursor()
    cur.execute("SELECT * FROM athletes WHERE email=?",(email,))
    if not cur.fetchone():
        cur.execute("INSERT INTO athletes (email, first_name, last_name, xp, xp_points, level) VALUES (?,?,?,?,?,?)",(email,"Athlete","YO",0,0,"Bronze"))
        conn.commit()
    conn.close()
def get_active_cycle(email):
    conn=get_conn(); cur=conn.cursor()
    cur.execute("SELECT cycle_id, cycle_name FROM assigned_cycles WHERE athlete_email=? AND status='active' ORDER BY id DESC LIMIT 1",(email,))
    r=cur.fetchone(); conn.close()
    return {"cycle_id":r["cycle_id"],"cycle_name":r["cycle_name"]} if r else None
def assign_cycle_to_athlete(email,cid,name="Cycle Premium"):
    conn=get_conn(); cur=conn.cursor()
    cur.execute("INSERT INTO assigned_cycles (athlete_email,cycle_id,cycle_name,status) VALUES (?,?,?,'active')",(email,cid,name)); conn.commit(); conn.close()
def complete_session(email,cid):
    try:
        init_db_v1(); get_or_create_athlete(email)
        if not get_active_cycle(email): assign_cycle_to_athlete(email,cid)
        conn=get_conn(); cur=conn.cursor()
        cur.execute("UPDATE athletes SET xp=COALESCE(xp,0)+50, xp_points=COALESCE(xp_points,0)+50, total_sessions=COALESCE(total_sessions,0)+1 WHERE email=?",(email,))
        cur.execute("INSERT INTO completed_sessions (athlete_email,cycle_id,xp_gained) VALUES (?,?,50)",(email,cid))
        cur.execute("SELECT xp, level FROM athletes WHERE email=?",(email,)); r=cur.fetchone(); conn.commit(); conn.close()
        return {"success":True,"xp":r["xp"],"level":r["level"]}
    except Exception as e:
        import traceback; traceback.print_exc(); return {"success":False,"error":str(e)}
