import oracledb
from dotenv import load_dotenv
import os

load_dotenv()

_con = None


def get_con():
    global _con
    if _con is None:
        _con = oracledb.connect(
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            dsn=os.environ["DB_DSN"],
        )
        _con.autocommit = False
    return _con


def execute(sql, params=None):
    """Izvrsava DML/DDL/PL-SQL. Vraca (affected_rows, None) ili (None, error_string)."""
    con = get_con()
    try:
        with con.cursor() as cur:
            cur.execute(sql, params or {})
            return cur.rowcount, None
    except oracledb.Error as e:
        return None, str(e)


def fetchall(sql, params=None):
    """Vraca (columns, rows, None) ili (None, None, error_string)."""
    con = get_con()
    try:
        with con.cursor() as cur:
            cur.execute(sql, params or {})
            columns = [col[0] for col in cur.description]
            rows = cur.fetchall()
            return columns, rows, None
    except oracledb.Error as e:
        return None, None, str(e)


def insert_rowid(sql, binds):
    """Izvrsava INSERT i vraca cursor.lastrowid. Vraca (rowid, None) ili (None, error)."""
    con = get_con()
    try:
        with con.cursor() as cur:
            cur.execute(sql, binds)
            return cur.lastrowid, None
    except oracledb.Error as e:
        return None, str(e)


def commit():
    get_con().commit()


def rollback():
    get_con().rollback()


def has_pending_tx():
    """Proverava da li postoji otvorena transakcija. NULL = nema, string = ima."""
    _, rows, err = fetchall(
        "SELECT DBMS_TRANSACTION.LOCAL_TRANSACTION_ID FROM dual"
    )
    if err:
        return False
    return rows[0][0] is not None
