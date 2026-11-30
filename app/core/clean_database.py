# -*- coding: utf-8 -*-

from app.core.database import get_connection


def print_section(title):
    print()
    print("=" * 70)
    print(title)
    print("=" * 70)


def main():
    connection = get_connection()

    try:
        connection.execute("PRAGMA foreign_keys = ON")

        # ============================================================
        # 1. PRATIQUANTS ORPHELINS DANS SESSIONS
        # ============================================================

        print_section("SESSIONS -> ATHLETES")

        rows = connection.execute(
            """
            SELECT
                s.id,
                s.athlete_id
            FROM sessions s
            LEFT JOIN athletes a
                ON a.id = s.athlete_id
            WHERE
                s.athlete_id IS NOT NULL
                AND a.id IS NULL
            ORDER BY s.id
            """
        ).fetchall()

        print(f"Sessions avec pratiquant inexistant : {len(rows)}")

        for row in rows:
            print(dict(row))

        # ============================================================
        # 2. SESSION_EXERCISES ORPHELINS
        # ============================================================

        print_section("SESSION_EXERCISES -> SESSIONS / EXERCISES")

        rows = connection.execute(
            """
            SELECT
                se.id,
                se.session_id,
                se.exercise_id
            FROM session_exercises se
            LEFT JOIN sessions s
                ON s.id = se.session_id
            LEFT JOIN exercises e
                ON e.id = se.exercise_id
            WHERE
                s.id IS NULL
                OR e.id IS NULL
            ORDER BY se.id
            """
        ).fetchall()

        print(
            f"Liaisons session/exercice orphelines : {len(rows)}"
        )

        for row in rows:
            print(dict(row))

        # ============================================================
        # 3. EXERCISE_MEDIA ORPHELINS
        # ============================================================

        print_section("EXERCISE_MEDIA -> EXERCISES / MEDIA")

        rows = connection.execute(
            """
            SELECT
                em.id,
                em.exercise_id,
                em.media_id
            FROM exercise_media em
            LEFT JOIN exercises e
                ON e.id = em.exercise_id
            LEFT JOIN media m
                ON m.id = em.media_id
            WHERE
                e.id IS NULL
                OR m.id IS NULL
            ORDER BY em.id
            """
        ).fetchall()

        print(
            f"Liaisons exercice/mdia orphelines : {len(rows)}"
        )

        for row in rows:
            print(dict(row))

        # ============================================================
        # 4. SESSION_MEDIA ORPHELINS
        # ============================================================

        print_section("SESSION_MEDIA -> SESSIONS / MEDIA")

        rows = connection.execute(
            """
            SELECT
                sm.id,
                sm.session_id,
                sm.media_id
            FROM session_media sm
            LEFT JOIN sessions s
                ON s.id = sm.session_id
            LEFT JOIN media m
                ON m.id = sm.media_id
            WHERE
                s.id IS NULL
                OR m.id IS NULL
            ORDER BY sm.id
            """
        ).fetchall()

        print(
            f"Liaisons sance/mdia orphelines : {len(rows)}"
        )

        for row in rows:
            print(dict(row))

        # ============================================================
        # 5. MEDIA -> USERS
        # ============================================================

        print_section("MEDIA -> USERS")

        rows = connection.execute(
            """
            SELECT
                m.id,
                m.user_id
            FROM media m
            LEFT JOIN users u
                ON u.id = m.user_id
            WHERE
                m.user_id IS NOT NULL
                AND u.id IS NULL
            ORDER BY m.id
            """
        ).fetchall()

        print(
            f"Mdias avec utilisateur inexistant : {len(rows)}"
        )

        for row in rows:
            print(dict(row))

        # ============================================================
        # 6. DOUBLONS EXERCISE_MEDIA
        # ============================================================

        print_section("DOUBLONS EXERCISE_MEDIA")

        rows = connection.execute(
            """
            SELECT
                exercise_id,
                media_id,
                COUNT(*) AS nombre
            FROM exercise_media
            GROUP BY
                exercise_id,
                media_id
            HAVING COUNT(*) > 1
            ORDER BY
                exercise_id,
                media_id
            """
        ).fetchall()

        print(
            f"Groupes de doublons exercise_media : {len(rows)}"
        )

        for row in rows:
            print(dict(row))

        # ============================================================
        # 7. DOUBLONS SESSION_MEDIA
        # ============================================================

        print_section("DOUBLONS SESSION_MEDIA")

        rows = connection.execute(
            """
            SELECT
                session_id,
                media_id,
                COUNT(*) AS nombre
            FROM session_media
            GROUP BY
                session_id,
                media_id
            HAVING COUNT(*) > 1
            ORDER BY
                session_id,
                media_id
            """
        ).fetchall()

        print(
            f"Groupes de doublons session_media : {len(rows)}"
        )

        for row in rows:
            print(dict(row))

        # ============================================================
        # 8. DOUBLONS SESSION_EXERCISES
        # ============================================================

        print_section("DOUBLONS SESSION_EXERCISES")

        rows = connection.execute(
            """
            SELECT
                session_id,
                exercise_id,
                COUNT(*) AS nombre
            FROM session_exercises
            GROUP BY
                session_id,
                exercise_id
            HAVING COUNT(*) > 1
            ORDER BY
                session_id,
                exercise_id
            """
        ).fetchall()

        print(
            "ATTENTION : ces doublons ne seront PAS supprims "
            "automatiquement."
        )

        print(
            f"Groupes potentiellement multiples : {len(rows)}"
        )

        for row in rows:
            print(dict(row))

        # ============================================================
        # 9. DOUBLONS PRATIQUANTS
        # ============================================================

        print_section("DOUBLONS ATHLETES")

        rows = connection.execute(
            """
            SELECT
                LOWER(TRIM(first_name)) AS first_name,
                LOWER(TRIM(last_name)) AS last_name,
                COUNT(*) AS nombre
            FROM athletes
            GROUP BY
                LOWER(TRIM(first_name)),
                LOWER(TRIM(last_name))
            HAVING COUNT(*) > 1
            ORDER BY
                last_name,
                first_name
            """
        ).fetchall()

        print(
            "ATTENTION : doublons de nom/prnom potentiels."
        )

        print(
            f"Groupes potentiellement dupliqus : {len(rows)}"
        )

        for row in rows:
            print(dict(row))

        # ============================================================
        # 10. DOUBLONS EXERCICES
        # ============================================================

        print_section("DOUBLONS EXERCISES")

        rows = connection.execute(
            """
            SELECT
                LOWER(TRIM(name)) AS name,
                COUNT(*) AS nombre
            FROM exercises
            GROUP BY
                LOWER(TRIM(name))
            HAVING COUNT(*) > 1
            ORDER BY
                name
            """
        ).fetchall()

        print(
            "ATTENTION : doublons d'exercices potentiels."
        )

        print(
            f"Groupes potentiellement dupliqus : {len(rows)}"
        )

        for row in rows:
            print(dict(row))

        # ============================================================
        # 11. SQLITE INTEGRITY CHECK
        # ============================================================

        print_section("SQLITE INTEGRITY CHECK")

        result = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()

        print(result[0])

        # ============================================================
        # 12. FOREIGN KEY CHECK
        # ============================================================

        print_section("FOREIGN KEY CHECK")

        rows = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        print(
            f"Erreurs de cls trangres : {len(rows)}"
        )

        for row in rows:
            print(row)

        print_section("FIN DU DIAGNOSTIC")

        print(
            "AUCUNE DONNE N'A T SUPPRIME."
        )

    finally:
        connection.close()


if __name__ == "__main__":
    main()