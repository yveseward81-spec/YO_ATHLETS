# models/payment_model.py
from database.db import get_connection
import uuid

def create_pending_payment(athlete_email, cycle_id, stripe_session_id):
    conn = get_connection()
    conn.execute("INSERT INTO payments (athlete_email, cycle_id, stripe_session_id, status) VALUES (?, ?, ?, 'pending')",
                 (athlete_email, cycle_id, stripe_session_id))
    conn.commit()
    conn.close()

def confirm_payment_and_activate(stripe_session_id):
    conn = get_connection()
    payment = conn.execute("SELECT * FROM payments WHERE stripe_session_id = ?", (stripe_session_id,)).fetchone()
    if payment:
        conn.execute("UPDATE payments SET status='paid' WHERE id=?", (payment['id'],))
        # Auto activation
        conn.execute("INSERT OR IGNORE INTO assigned_cycles (athlete_email, cycle_id) VALUES (?, ?)",
                     (payment['athlete_email'], payment['cycle_id']))
        # Génère code activation auto pour traçabilité Admin
        code = f"YO-{uuid.uuid4().hex[:8].upper()}"
        conn.execute("INSERT INTO activation_codes (code, athlete_email, cycle_id) VALUES (?, ?, ?)",
                     (code, payment['athlete_email'], payment['cycle_id']))
        conn.commit()
    conn.close()
    return payment