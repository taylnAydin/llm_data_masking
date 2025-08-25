from .db_connection import get_db_connection
import uuid
import unicodedata
import sqlite3  # IntegrityError için

# --- normalize helper ---
def _normalize_original(s: str) -> str:
    if s is None:
        return ""
    s = unicodedata.normalize("NFKC", s)
    s = " ".join(s.strip().split())
    return s.casefold()

def find_mapping_by_original(run_id: str, original_value: str):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, run_id, original_value, masked_value, created_at, original_value_norm
        FROM mappings
        WHERE run_id = ?
        ORDER BY id
    """, (run_id,))
    rows = cur.fetchall()
    conn.close()

    norm_wanted = _normalize_original(original_value)
    for r in rows:
        # row is sqlite.Row, dict gibi erişilir
        if r["original_value_norm"] == norm_wanted:
            return r
    return None

def get_or_create_mapping(run_id: str, original_value: str, proposed_masked_value: str):
    """
    Aynı run + aynı normalized original varsa:
      -> mevcut (id, masked_value) döner (INSERT yapmaz).
    Yoksa:
      -> INSERT yapar ve (new_id, proposed_masked_value) döner.
    """
    norm_val = _normalize_original(original_value)

    # Önce hızlı yol: zaten var mı?
    existing = find_mapping_by_original(run_id, original_value)
    if existing:
        return existing["id"], existing["masked_value"]

    # Yoksa eklemeyi dene; eşzamanlı yarış durumunda UNIQUE patlarsa yakala
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """INSERT INTO mappings (run_id, original_value, original_value_norm, masked_value)
               VALUES (?, ?, ?, ?)""",
            (run_id, original_value, norm_val, proposed_masked_value)
        )
        conn.commit()
        new_id = cur.lastrowid
        return new_id, proposed_masked_value
    except sqlite3.IntegrityError:
        # UNIQUE (run_id, original_value_norm) ihlali; mevcut kaydı geri dön
        cur.execute(
            """SELECT id, run_id, original_value, masked_value, created_at, original_value_norm
               FROM mappings
               WHERE run_id = ? AND original_value_norm = ?""",
            (run_id, norm_val)
        )
        row = cur.fetchone()
        return row["id"], row["masked_value"]
    finally:
        conn.close()

def get_all_mappings(run_id: str = None):
    conn = get_db_connection()
    cur = conn.cursor()
    if run_id:
        cur.execute("""
            SELECT id, run_id, original_value, masked_value, created_at
            FROM mappings
            WHERE run_id = ?
            ORDER BY id
        """, (run_id,))
    else:
        cur.execute("""
            SELECT id, run_id, original_value, masked_value, created_at
            FROM mappings
            ORDER BY id
        """)
    rows = cur.fetchall()
    conn.close()
    return rows

def add_run(user_id: str | None = None, description: str | None = None) -> str:
    run_id = str(uuid.uuid4())
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO runs (run_id, user_id, description) VALUES (?, ?, ?)",
        (run_id, user_id, description)
    )
    conn.commit()
    conn.close()
    return run_id

def get_mappings_by_run(run_id: str):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT id, run_id, original_value, masked_value, created_at
           FROM mappings
           WHERE run_id = ?
           ORDER BY id""",
        (run_id,)
    )
    rows = cur.fetchall()
    conn.close()
    return rows