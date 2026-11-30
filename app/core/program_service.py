# -*- coding: utf-8 -*-
"""Création de modèles de programmes et génération des séances planifiées."""

from datetime import date, timedelta

from app.core.database import get_connection


def create_program(data):
    connection = get_connection()
    try:
        cursor = connection.execute(
            """INSERT INTO training_programs(name, objective, duration_weeks, notes)
               VALUES (?, ?, ?, ?)""",
            (data["name"], data["objective"], data["duration_weeks"], data["notes"]),
        )
        program_id = cursor.lastrowid
        for session in data["sessions"]:
            cursor = connection.execute(
                """INSERT INTO program_sessions(
                    program_id, week_number, day_offset, title, duration,
                    session_type, objective, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (program_id, session["week_number"], session["day_offset"],
                 session["title"], session["duration"], session["session_type"],
                 session["objective"], session["notes"]),
            )
            program_session_id = cursor.lastrowid
            for order, exercise in enumerate(session["exercises"], start=1):
                connection.execute(
                    """INSERT INTO program_session_exercises(
                        program_session_id, exercise_id, exercise_order, sets,
                        repetitions, duration, rest_time, notes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (program_session_id, exercise["exercise_id"], order,
                     exercise["sets"], exercise["repetitions"],
                     exercise["duration"], exercise["rest_time"], exercise["notes"]),
                )
        connection.commit()
        return program_id
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def assign_program(program_id, athlete_id, start_date):
    """Génère les séances et événements de planning à partir d'un cycle."""
    connection = get_connection()
    try:
        cursor = connection.execute(
            """INSERT INTO program_assignments(program_id, athlete_id, start_date)
               VALUES (?, ?, ?)""", (program_id, athlete_id, start_date)
        )
        assignment_id = cursor.lastrowid
        rows = connection.execute(
            """SELECT * FROM program_sessions WHERE program_id=?
               ORDER BY week_number, day_offset, id""", (program_id,)
        ).fetchall()
        start = date.fromisoformat(start_date)
        for row in rows:
            session_date = start + timedelta(days=(row["week_number"] - 1) * 7 + row["day_offset"])
            cursor = connection.execute(
                """INSERT INTO sessions(
                    athlete_id, title, session_date, duration, session_type,
                    objective, notes, status, program_assignment_id, program_session_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Planifiée', ?, ?)""",
                (athlete_id, row["title"], session_date.isoformat(), row["duration"],
                 row["session_type"], row["objective"], row["notes"], assignment_id, row["id"]),
            )
            session_id = cursor.lastrowid
            exercises = connection.execute(
                """SELECT * FROM program_session_exercises WHERE program_session_id=?
                   ORDER BY exercise_order, id""", (row["id"],)).fetchall()
            for exercise in exercises:
                connection.execute(
                    """INSERT INTO session_exercises(
                        session_id, exercise_id, exercise_order, sets, repetitions,
                        duration, rest_time, notes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (session_id, exercise["exercise_id"], exercise["exercise_order"],
                     exercise["sets"], exercise["repetitions"], exercise["duration"],
                     exercise["rest_time"], exercise["notes"]),
                )
            connection.execute(
                """INSERT INTO planning_events(
                    athlete_id, session_id, title, event_type, start_datetime,
                    description, status
                ) VALUES (?, ?, ?, 'training', ?, ?, 'Planifiée')""",
                (athlete_id, session_id, row["title"], f"{session_date.isoformat()} 09:00",
                 row["objective"] or ""),
            )
        connection.commit()
        return assignment_id, len(rows)
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def update_session_status(session_id, new_status):
    """Met à jour le statut d'une séance et synchronise le planning."""
    connection = get_connection()
    try:
        connection.execute(
            "UPDATE sessions SET status = ? WHERE id = ?",
            (new_status, session_id)
        )
        connection.execute(
            "UPDATE planning_events SET status = ? WHERE session_id = ?",
            (new_status, session_id)
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()