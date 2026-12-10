import json
import decimal
import array as arr_mod
import re
import copy

import oracledb
from flask import Flask, jsonify, request
import db
import recnik
import embedding as emb_mod
import opt_probe

app = Flask(__name__)


# --- Svaki dict odgovor dobija 'pending' automatski ---

@app.after_request
def dodaj_pending(response):
    if response.content_type and "application/json" in response.content_type:
        try:
            data = response.get_json(force=True, silent=True)
            if isinstance(data, dict):
                data["pending"] = db.has_pending_tx()
                response.data = json.dumps(data, ensure_ascii=False).encode("utf-8")
                response.content_type = "application/json; charset=utf-8"
        except Exception:
            pass
    return response


# --- Transakcija ---

@app.get("/api/transakcija")
def get_transakcija():
    return jsonify({"ok": True})  # pending dodaje after_request


@app.post("/api/commit")
def do_commit():
    db.commit()
    return jsonify({"ok": True})


@app.post("/api/rollback")
def do_rollback():
    db.rollback()
    return jsonify({"ok": True})


# --- Tabele i pogledi ---

@app.get("/api/tabele")
def get_tabele():
    return jsonify(recnik.tabele_s_kategorijom())


@app.get("/api/pogledi")
def get_pogledi():
    return jsonify(recnik.pogledi_s_kategorijom())


# --- Prikaz tabele/pogleda ---

def _ser(val, tip=""):
    """Konvertuje Oracle vrednost u JSON-bezbedan Python tip."""
    if val is None:
        return None
    if isinstance(val, oracledb.LOB):
        return val.read()
    if tip == "VECTOR" or isinstance(val, arr_mod.array):
        try:
            dims = len(val)
            preview = ", ".join(f"{v:.3f}" for v in list(val)[:4])
            return f"{dims} dim · [{preview}, …]"
        except Exception:
            return str(val)
    if isinstance(val, decimal.Decimal):
        return int(val) if val == val.to_integral_value() else float(val)
    return val


# --- Pomocne funkcije za genericki CRUD ---

def _auto_embedding(ime_up, vrednosti_up, pk_up):
    """Za RADNINALOG: ako je OPISNEISPRAVNOSTI u vrednostima i BrojNaloga je poznat,
    izracunava vektor i radi poseban UPDATE Embedding.
    Vraca (sql2, bind2_prikaz, rowcount2, err2) ili (None,)*4."""
    if ime_up != "RADNINALOG":
        return None, None, None, None
    opis = vrednosti_up.get("OPISNEISPRAVNOSTI")
    if not opis:
        return None, None, None, None
    broj_naloga = pk_up.get("BROJNALOGA")
    if not broj_naloga:
        return None, None, None, None
    try:
        v = emb_mod.napravi_vektor(str(opis))
        sql2 = "UPDATE RADNINALOG SET Embedding = :v WHERE BROJNALOGA = :b"
        rc2, err2 = db.execute(sql2, {"v": v, "b": broj_naloga})
        return sql2, {"v": "[vektor 384 dim]", "b": broj_naloga}, rc2, err2
    except Exception as e:
        return None, None, None, str(e)


def _vrednost_expr(tip, bind_name, val=None):
    """SQL izraz za bind promenljivu prema tipu kolone (None vrednost = direktan bind)."""
    if val is None:
        return f":{bind_name}"
    if tip == "DATE":
        return f"TO_DATE(:{bind_name}, 'DD.MM.YYYY')"
    if tip.startswith("TIMESTAMP"):
        return f"TO_TIMESTAMP(:{bind_name}, 'DD.MM.YYYY HH24:MI:SS')"
    if tip == "VECTOR":
        return f"TO_VECTOR(:{bind_name})"
    return f":{bind_name}"


def _build_select_parts(cols):
    """SELECT delovi sa TO_CHAR konverzijom za DATE/TIMESTAMP."""
    parts = []
    for naziv, tip, _ in cols:
        if tip == "DATE":
            parts.append(f"TO_CHAR({naziv}, 'DD.MM.YYYY')")
        elif tip.startswith("TIMESTAMP"):
            parts.append(f"TO_CHAR({naziv}, 'DD.MM.YYYY HH24:MI:SS')")
        else:
            parts.append(naziv)
    return parts


def _ser_red(row, cols):
    """Serijalizuje jedan red iz baze prema tipovima kolona."""
    tip_mapa = {c[0]: c[1] for c in cols}
    col_names = [c[0] for c in cols]
    return [_ser(val, tip_mapa.get(col_names[i], "")) for i, val in enumerate(row)]


def _recitaj_rowid(ime_up, rowid, cols):
    """Re-cita red po ROWID posle INSERT-a u tabelu."""
    select_str = ", ".join(_build_select_parts(cols))
    sql = f"SELECT {select_str} FROM {ime_up} WHERE ROWID = :rid"
    _, rows, err = db.fetchall(sql, {"rid": rowid})
    if err or not rows:
        return None, err
    return _ser_red(rows[0], cols), None


def _recitaj_pk(ime_up, pk_kols, pk_binds, cols, tip_mapa):
    """Re-cita red po PK vrednostima posle UPDATE-a ili INSERT-a u pogled."""
    select_str = ", ".join(_build_select_parts(cols))
    where_parts = [
        f"{pk_kol} = {_vrednost_expr(tip_mapa.get(pk_kol, ''), f'pk{i}', pk_binds.get(f'pk{i}'))}"
        for i, pk_kol in enumerate(pk_kols)
    ]
    sql = f"SELECT {select_str} FROM {ime_up} WHERE {' AND '.join(where_parts)}"
    _, rows, err = db.fetchall(sql, pk_binds)
    if err or not rows:
        return None, err
    return _ser_red(rows[0], cols), None


# --- Prikaz tabele/pogleda ---

@app.get("/api/tabela/<ime>")
def get_tabela_redovi(ime):
    ime_up = ime.upper()
    if ime_up not in recnik.tabele() and ime_up not in recnik.pogledi():
        return jsonify({"greska": f"'{ime_up}' nije poznata tabela ni pogled"}), 404

    stranica = max(1, int(request.args.get("stranica", 1)))
    po_strani = 20
    offset = (stranica - 1) * po_strani

    cols = recnik.kolone(ime_up)
    pk_cols = recnik.primarni_kljuc(ime_up)
    pk_set = set(pk_cols)

    select_str = ", ".join(_build_select_parts(cols))
    order_str  = ", ".join(pk_cols) if pk_cols else "1"

    filter_kol = request.args.get("filter_kol", "").strip().upper()
    filter_val = request.args.get("filter_val", "").strip()

    bind_filter = {}
    where_filter = ""
    if filter_kol and filter_val:
        kol_names = [c[0] for c in cols]
        if filter_kol in kol_names:
            where_filter = f" WHERE {filter_kol} = :fkol"
            bind_filter["fkol"] = filter_val

    sql_count = f"SELECT COUNT(*) FROM {ime_up}{where_filter}"
    sql_data  = (
        f"SELECT {select_str} FROM {ime_up}{where_filter} "
        f"ORDER BY {order_str} "
        f"OFFSET :offset ROWS FETCH NEXT :limit ROWS ONLY"
    )
    bind = {**bind_filter, "offset": offset, "limit": po_strani}

    _, count_rows, err = db.fetchall(sql_count, bind_filter)
    if err:
        return jsonify({"greska": err, "sql": sql_count, "bind": bind_filter})
    ukupno = count_rows[0][0]

    _, rows, err = db.fetchall(sql_data, bind)
    if err:
        return jsonify({"greska": err, "sql": sql_data, "bind": bind})

    ser_rows = [_ser_red(row, cols) for row in rows]

    return jsonify({
        "kolone": [
            {"naziv": c[0], "tip": c[1], "nullable": c[2], "pk": c[0] in pk_set}
            for c in cols
        ],
        "redovi":    ser_rows,
        "ukupno":    ukupno,
        "stranica":  stranica,
        "po_strani": po_strani,
        "sql":       sql_data,
        "bind":      bind,
        "greska":    None,
    })


# --- INSERT ---

@app.post("/api/tabela/<ime>")
def insert_red(ime):
    ime_up = ime.upper()
    if ime_up not in recnik.tabele() and ime_up not in recnik.pogledi():
        return jsonify({"greska": f"'{ime_up}' nije poznata tabela ni pogled"}), 404

    body = request.json or {}
    # Prazna polja se izostavljaju – DEFAULT i BEFORE trigeri ce ih popuniti
    vrednosti = {k.upper(): v for k, v in body.items() if v not in ("", None)}

    if not vrednosti:
        return jsonify({"greska": "Nema vrednosti za unos", "sql": "", "bind": {}, "red": None})

    cols = recnik.kolone(ime_up)
    tip_mapa = {c[0]: c[1] for c in cols}
    pk_kols = recnik.primarni_kljuc(ime_up)

    kol_names = list(vrednosti.keys())
    binds = {f"v{i}": v for i, v in enumerate(vrednosti.values())}
    cols_sql = ", ".join(kol_names)
    vals_sql = ", ".join(
        _vrednost_expr(tip_mapa.get(k, ""), f"v{i}", v)
        for i, (k, v) in enumerate(vrednosti.items())
    )

    je_tabela = ime_up in recnik.tabele()

    if je_tabela:
        sql = f"INSERT INTO {ime_up} ({cols_sql}) VALUES ({vals_sql})"
        rowid, err = db.insert_rowid(sql, binds)
        if err:
            return jsonify({"greska": err, "sql": sql, "bind": binds, "red": None})
        red, re_err = _recitaj_rowid(ime_up, rowid, cols)
        # Auto-embedding za RADNINALOG
        pk_from_red = {}
        if red is not None:
            for pk_kol in pk_kols:
                idx = next((i for i, c in enumerate(cols) if c[0] == pk_kol), None)
                if idx is not None:
                    pk_from_red[pk_kol] = red[idx]
        sql2, bind2, rc2, err2 = _auto_embedding(ime_up, vrednosti, pk_from_red)
        resp = {"greska": re_err, "sql": sql, "bind": binds, "red": red, "redova": 1}
        if sql2:
            resp["sql2"] = sql2; resp["bind2"] = bind2
            resp["redova2"] = rc2; resp["greska2"] = err2
        return jsonify(resp)
    else:
        sql = f"INSERT INTO {ime_up} ({cols_sql}) VALUES ({vals_sql})"
        rowcount, err = db.execute(sql, binds)
        if err:
            return jsonify({"greska": err, "sql": sql, "bind": binds, "red": None})
        red = None
        pk_binds = {f"pk{i}": vrednosti.get(pk_kol) for i, pk_kol in enumerate(pk_kols)}
        if all(v is not None for v in pk_binds.values()):
            red, _ = _recitaj_pk(ime_up, pk_kols, pk_binds, cols, tip_mapa)
        return jsonify({"greska": None, "sql": sql, "bind": binds, "red": red, "redova": rowcount or 1})


# --- UPDATE ---

@app.put("/api/tabela/<ime>")
def update_red(ime):
    ime_up = ime.upper()
    if ime_up not in recnik.tabele() and ime_up not in recnik.pogledi():
        return jsonify({"greska": f"'{ime_up}' nije poznata tabela ni pogled"}), 404

    body = request.json or {}
    pk = {k.upper(): v for k, v in (body.get("pk") or {}).items()}
    # Prazna vrednost u UPDATE = NULL
    izmene = {k.upper(): (None if v == "" else v) for k, v in (body.get("izmene") or {}).items()}

    if not izmene:
        return jsonify({"greska": "Nema izmena", "sql": "", "bind": {}, "red": None})

    cols = recnik.kolone(ime_up)
    tip_mapa = {c[0]: c[1] for c in cols}
    pk_kols = recnik.primarni_kljuc(ime_up)

    binds = {}
    set_parts = []
    for i, (kol, val) in enumerate(izmene.items()):
        set_parts.append(f"{kol} = {_vrednost_expr(tip_mapa.get(kol, ''), f'v{i}', val)}")
        binds[f"v{i}"] = val

    where_parts = []
    for i, pk_kol in enumerate(pk_kols):
        val = pk.get(pk_kol)
        where_parts.append(f"{pk_kol} = {_vrednost_expr(tip_mapa.get(pk_kol, ''), f'pk{i}', val)}")
        binds[f"pk{i}"] = val

    sql = f"UPDATE {ime_up} SET {', '.join(set_parts)} WHERE {' AND '.join(where_parts)}"
    rowcount, err = db.execute(sql, binds)
    if err:
        return jsonify({"greska": err, "sql": sql, "bind": binds, "red": None})

    # Auto-embedding za RADNINALOG
    sql2, bind2, rc2, err2 = _auto_embedding(ime_up, izmene, pk)

    pk_binds = {f"pk{i}": pk.get(pk_kol) for i, pk_kol in enumerate(pk_kols)}
    red, re_err = _recitaj_pk(ime_up, pk_kols, pk_binds, cols, tip_mapa)
    resp = {"greska": re_err, "sql": sql, "bind": binds, "red": red, "redova": rowcount}
    if sql2:
        resp["sql2"] = sql2; resp["bind2"] = bind2
        resp["redova2"] = rc2; resp["greska2"] = err2
    return jsonify(resp)


# --- DELETE ---

@app.delete("/api/tabela/<ime>")
def delete_red(ime):
    ime_up = ime.upper()
    if ime_up not in recnik.tabele() and ime_up not in recnik.pogledi():
        return jsonify({"greska": f"'{ime_up}' nije poznata tabela ni pogled"}), 404

    body = request.json or {}
    pk = {k.upper(): v for k, v in (body.get("pk") or {}).items()}

    cols = recnik.kolone(ime_up)
    tip_mapa = {c[0]: c[1] for c in cols}
    pk_kols = recnik.primarni_kljuc(ime_up)

    if not pk_kols:
        return jsonify({"greska": "Tabela nema definisan PK", "sql": "", "bind": {}})

    binds = {}
    where_parts = []
    for i, pk_kol in enumerate(pk_kols):
        val = pk.get(pk_kol)
        where_parts.append(f"{pk_kol} = {_vrednost_expr(tip_mapa.get(pk_kol, ''), f'pk{i}', val)}")
        binds[f"pk{i}"] = val

    sql = f"DELETE FROM {ime_up} WHERE {' AND '.join(where_parts)}"
    rowcount, err = db.execute(sql, binds)
    return jsonify({"greska": err, "sql": sql, "bind": binds, "redova": rowcount})


# --- SQL konzola + testovi ---

@app.get("/api/probe/<tip>")
def get_probe(tip):
    mapa = {
        "indeksi":      opt_probe.PROBE_INDEKSI,
        "horizontalno": opt_probe.PROBE_HORIZONTALNO,
        "vertikalno":   opt_probe.PROBE_VERTIKALNO,
        "hcv":          opt_probe.PROBE_HCV,
        "sdv":          opt_probe.PROBE_SDV,
        "json":         opt_probe.PROBE_JSON,
        "vektor":       opt_probe.PROBE_VEKTOR,
    }
    if tip not in mapa:
        return jsonify({"greska": f"Nepoznat tip probe: {tip}"}), 404
    return jsonify({"probe": mapa[tip]})


@app.get("/api/primeri")
def get_primeri():
    try:
        from primeri import PRIMERI
        return jsonify([{"id": p["id"], "naziv": p["naziv"]} for p in PRIMERI])
    except ImportError:
        return jsonify([])


@app.get("/api/primeri/<id_>")
def get_primer(id_):
    try:
        from primeri import PRIMERI
    except ImportError:
        return jsonify({"greska": "primeri.py nije pronađen"}), 404

    primer = next((p for p in PRIMERI if p["id"] == id_), None)
    if not primer:
        return jsonify({"greska": f"Primer '{id_}' nije pronađen"}), 404

    p = copy.deepcopy(primer)
    for t in p.get("trigeri", []):
        if t.get("naziv"):
            _, rows, _ = db.fetchall(
                "SELECT STATUS FROM user_triggers WHERE trigger_name = :n",
                {"n": t["naziv"].upper()}
            )
            t["status"] = rows[0][0] if rows else "UNKNOWN"
        else:
            t["status"] = None
    return jsonify(p)


@app.get("/api/primeri/<id_>/tabela/<ime>")
def get_primer_tabela(id_, ime):
    try:
        from primeri import PRIMERI
    except ImportError:
        return jsonify({"greska": "primeri.py nije pronađen"}), 404

    primer = next((p for p in PRIMERI if p["id"] == id_), None)
    if not primer:
        return jsonify({"greska": f"Primer '{id_}' nije pronađen"}), 404

    ime_up = ime.upper()
    tabela_cfg = next((t for t in primer.get("tabele", []) if t["ime"] == ime_up), None)
    if not tabela_cfg:
        return jsonify({"greska": f"Tabela '{ime_up}' nije u primeru '{id_}'"}), 404

    cols = recnik.kolone(ime_up)
    pk_set = set(recnik.primarni_kljuc(ime_up))
    kol_kopija_set = set(tabela_cfg.get("kol_kopija", []))
    select_str = ", ".join(_build_select_parts(cols))
    pk_cols = recnik.primarni_kljuc(ime_up)
    order_str = ", ".join(pk_cols) if pk_cols else "1"

    filter_kol = tabela_cfg.get("filter_kol")
    filter_min = tabela_cfg.get("filter_min")
    filter_max = tabela_cfg.get("filter_max")
    filter_val = request.args.get("filter_val", "").strip()

    bind = {}
    where = ""
    if filter_kol:
        kol_names = [c[0] for c in cols]
        if filter_kol not in kol_names:
            return jsonify({"greska": f"Filter kolona '{filter_kol}' ne postoji"}), 400
        if filter_val:
            where = f" WHERE {filter_kol} = :fv"
            bind["fv"] = filter_val
        elif filter_min is not None and filter_max is not None:
            where = f" WHERE {filter_kol} BETWEEN :fmin AND :fmax"
            bind["fmin"] = filter_min
            bind["fmax"] = filter_max

    po_strani = 20
    stranica = max(1, int(request.args.get("stranica", 1)))
    offset = (stranica - 1) * po_strani

    sql_count = f"SELECT COUNT(*) FROM {ime_up}{where}"
    _, cnt_rows, cnt_err = db.fetchall(sql_count, bind)
    ukupno = cnt_rows[0][0] if (cnt_rows and not cnt_err) else 0

    bind_page = dict(bind)
    bind_page["pg_offset"] = offset
    bind_page["pg_limit"] = po_strani
    sql = (
        f"SELECT {select_str} FROM {ime_up}{where} "
        f"ORDER BY {order_str} "
        f"OFFSET :pg_offset ROWS FETCH NEXT :pg_limit ROWS ONLY"
    )
    _, rows, err = db.fetchall(sql, bind_page)
    if err:
        return jsonify({"greska": err, "sql": sql, "bind": bind_page})

    return jsonify({
        "kolone": [
            {
                "naziv": c[0], "tip": c[1], "nullable": c[2],
                "pk": c[0] in pk_set,
                "kopija": c[0] in kol_kopija_set,
            }
            for c in cols
        ],
        "redovi": [_ser_red(row, cols) for row in rows],
        "ukupno": ukupno,
        "stranica": stranica,
        "po_strani": po_strani,
        "sql": sql,
        "bind": bind_page,
        "greska": None,
    })


def _split_sql(sql):
    """Razdvaja SQL na naredbe po ';'; PL/SQL blokove (BEGIN/DECLARE) ne deli."""
    sql = sql.strip()
    if not sql:
        return []
    clean = re.sub(r'--[^\n]*', '', sql, flags=re.MULTILINE)
    clean = re.sub(r'/\*.*?\*/', '', clean, flags=re.DOTALL).strip().upper()
    if re.match(r'(BEGIN|DECLARE|CREATE\s+(OR\s+REPLACE\s+)?(PROCEDURE|FUNCTION|TRIGGER|PACKAGE))\b', clean):
        return [sql]
    parts = sql.split(';')
    result = []
    for part in parts:
        s = part.strip()
        if s:
            content = re.sub(r'--[^\n]*', '', s, flags=re.MULTILINE).strip()
            if content:
                result.append(s)
    return result


@app.post("/api/sql")
def exec_sql():
    body = request.json or {}
    sql = (body.get("sql") or "").strip()
    if not sql:
        return jsonify({"naredbe": [], "greska": "SQL je prazan"})

    naredbe_txt = _split_sql(sql)
    naredbe = []
    for stmt in naredbe_txt:
        clean = re.sub(r'--[^\n]*', '', stmt, flags=re.MULTILINE).strip()
        clean_up = clean.upper().lstrip()
        if clean_up.startswith("SELECT") or clean_up.startswith("WITH"):
            cols, rows, err = db.fetchall(stmt)
            if err:
                naredbe.append({"sql": stmt, "greska": err, "kolone": None, "redovi": None, "redova": None})
            else:
                ser_rows = [[_ser(v) for v in row] for row in rows]
                naredbe.append({"sql": stmt, "greska": None, "kolone": cols, "redovi": ser_rows, "redova": len(rows)})
        else:
            rowcount, err = db.execute(stmt)
            naredbe.append({"sql": stmt, "greska": err, "kolone": None, "redovi": None, "redova": rowcount})

    return jsonify({"naredbe": naredbe})


# --- Optimizacija – sistemski podaci ---

@app.get("/api/opt/indeksi")
def opt_indeksi():
    sql_idx = """
        SELECT i.index_name, i.index_type, i.table_name, i.uniqueness, i.status
        FROM user_indexes i
        WHERE i.index_name IN ('IX_RN_SASIJA', 'IX_RN_DATUM', 'IX_RAC_KOM_DATUM')
        ORDER BY i.index_name
    """
    sql_kol = """
        SELECT index_name, column_name, column_position
        FROM user_ind_columns
        WHERE index_name IN ('IX_RN_SASIJA', 'IX_RN_DATUM', 'IX_RAC_KOM_DATUM')
        ORDER BY index_name, column_position
    """
    _, idx_rows, err1 = db.fetchall(sql_idx)
    _, kol_rows, err2 = db.fetchall(sql_kol)
    if err1 or err2:
        return jsonify({"greska": err1 or err2})
    kol_mapa = {}
    for r in kol_rows:
        kol_mapa.setdefault(r[0], []).append(r[1])
    rezultat = [
        {
            "naziv": r[0],
            "tip": r[1],
            "tabela": r[2],
            "jedinstven": r[3],
            "status": r[4],
            "kolone": kol_mapa.get(r[0], []),
        }
        for r in idx_rows
    ]
    return jsonify({"indeksi": rezultat})


@app.get("/api/opt/particije")
def opt_particije():
    sql = """
        SELECT partition_name, high_value, num_rows, partition_position
        FROM user_tab_partitions
        WHERE table_name = 'RACUN'
        ORDER BY partition_position
    """
    _, rows, err = db.fetchall(sql)
    if err:
        return jsonify({"greska": err})
    return jsonify({
        "particije": [
            {
                "naziv": r[0],
                "high_value": str(r[1]) if r[1] else None,
                "num_rows": r[2],
                "pozicija": r[3],
            }
            for r in rows
        ]
    })


@app.post("/api/opt/stats")
def opt_stats():
    sql = "BEGIN DBMS_STATS.GATHER_TABLE_STATS(USER, 'RACUN'); END;"
    _, err = db.execute(sql)
    return jsonify({"greska": err, "sql": sql, "bind": {}})


@app.get("/api/opt/chk-treb-rj")
def opt_chk_treb_rj():
    sql_chk = """
        SELECT search_condition, status
        FROM user_constraints
        WHERE table_name = 'TREBOVANJE' AND constraint_name = 'CHK_TREB_RJ'
    """
    sql_proc = """
        SELECT status FROM user_procedures
        WHERE object_name = 'P_IZMENI_SIFRE_RJ' AND procedure_name IS NULL
    """
    _, rows, err = db.fetchall(sql_chk)
    _, proc_rows, _ = db.fetchall(sql_proc)
    sc = rows[0][0] if rows else None
    status = rows[0][1] if rows else None
    proc_status = proc_rows[0][0] if proc_rows else "UNKNOWN"
    return jsonify({
        "search_condition": str(sc) if sc else None,
        "status": status,
        "procedura_status": proc_status,
        "greska": err,
    })


@app.post("/api/opt/p-izmeni-sifre-rj")
def opt_p_izmeni_sifre_rj():
    body = request.json or {}
    vrednosti = (body.get("vrednosti") or "").strip()
    if not vrednosti:
        return jsonify({"greska": "Vrednosti su prazne", "sql": "", "bind": {}, "search_condition": None})
    sql = "BEGIN p_izmeni_sifre_rj(:v); END;"
    _, err = db.execute(sql, {"v": vrednosti})
    _, sc_rows, _ = db.fetchall(
        "SELECT search_condition FROM user_constraints WHERE table_name='TREBOVANJE' AND constraint_name='CHK_TREB_RJ'"
    )
    sc = str(sc_rows[0][0]) if sc_rows and sc_rows[0][0] else None
    return jsonify({"greska": err, "sql": sql, "bind": {"v": vrednosti}, "search_condition": sc})


@app.get("/api/opt/zapisnik-status")
def opt_zapisnik_status():
    sql_obj = """
        SELECT 'TABELA' tip, table_name naziv, 'VALID' status FROM user_tables
        WHERE table_name IN ('ZAPISNIK', 'ZAPISNIKNAPOMENE')
        UNION ALL
        SELECT 'POGLED', view_name, 'VALID' FROM user_views WHERE view_name = 'ZAPISNIKPUN'
        UNION ALL
        SELECT 'TRIGER', trigger_name, status FROM user_triggers
        WHERE trigger_name = 'TRG_ZAPISNIKPUN_INS'
        UNION ALL
        SELECT 'FK', constraint_name,
               CASE status WHEN 'ENABLED' THEN 'ENABLED' ELSE status END
        FROM user_constraints
        WHERE constraint_name IN ('FK_ZAPNAP_ZAPISNIK', 'FK_KS_ZAPISNIK')
        ORDER BY 1, 2
    """
    sql_fk_detail = """
        SELECT constraint_name, delete_rule
        FROM user_constraints
        WHERE constraint_name = 'FK_ZAPNAP_ZAPISNIK'
    """
    _, rows, err = db.fetchall(sql_obj)
    _, fk_rows, _ = db.fetchall(sql_fk_detail)
    delete_rule = fk_rows[0][1] if fk_rows else None
    objekti = [{"tip": r[0], "naziv": r[1], "status": r[2]} for r in rows]
    for o in objekti:
        if o["naziv"] == "FK_ZAPNAP_ZAPISNIK" and delete_rule:
            o["detalj"] = f"ON DELETE {delete_rule}"
    return jsonify({"objekti": objekti, "greska": err})


@app.get("/api/opt/sume-status")
def opt_sume_status():
    sql_trg = """
        SELECT trigger_name, trigger_type, triggering_event, status
        FROM user_triggers
        WHERE trigger_name IN ('TRG_SR_IZNOSI', 'TRG_RAC_BU_IZNOSI_ZABRANA')
        ORDER BY trigger_name
    """
    sql_kol = """
        SELECT column_name, data_type, data_length, data_precision, data_scale, data_default
        FROM user_tab_columns
        WHERE table_name = 'RACUN'
          AND column_name IN ('UKUPNAOSNOVICA', 'UKUPANPDV', 'UKUPANIZNOS')
        ORDER BY column_id
    """
    _, trg_rows, err1 = db.fetchall(sql_trg)
    _, kol_rows, err2 = db.fetchall(sql_kol)
    return jsonify({
        "trigeri": [
            {"naziv": r[0], "tip": r[1], "dogadjaj": r[2], "status": r[3]}
            for r in trg_rows
        ],
        "kolone": [
            {
                "naziv": r[0],
                "tip": f"NUMBER({r[3]},{r[4]})" if r[3] else r[1],
                "default": str(r[5]).strip() if r[5] else None,
            }
            for r in kol_rows
        ],
        "greska": err1 or err2,
    })


# --- Deo 4a: JSON ---

@app.get("/api/deo4/json-status")
def deo4_json_status():
    sql_chk = """
        SELECT search_condition, status
        FROM user_constraints
        WHERE constraint_name = 'CHK_VOZ_TEHNICKI_PODACI'
    """
    sql_kol = """
        SELECT column_name, data_type, nullable
        FROM user_tab_columns
        WHERE table_name = 'VOZILO' AND column_name = 'TEHNICKIPODACI'
    """
    _, chk_rows, err1 = db.fetchall(sql_chk)
    _, kol_rows, err2 = db.fetchall(sql_kol)
    return jsonify({
        "check": {
            "naziv": "CHK_VOZ_TEHNICKI_PODACI",
            "search_condition": str(chk_rows[0][0]) if chk_rows else None,
            "status": chk_rows[0][1] if chk_rows else None,
        },
        "kolona": {
            "naziv": kol_rows[0][0] if kol_rows else "TEHNICKIPODACI",
            "tip": kol_rows[0][1] if kol_rows else "JSON",
            "nullable": kol_rows[0][2] if kol_rows else None,
        },
        "greska": err1 or err2,
    })


@app.post("/api/deo4/hibridni")
def deo4_hibridni():
    body = request.json or {}
    gorivo = (body.get("gorivo") or "").strip()
    if not gorivo:
        return jsonify({"greska": "Gorivo je prazno", "sql": "", "bind": {}, "kolone": None, "redovi": None})
    sql = """
        SELECT rn.BrojNaloga, TO_CHAR(rn.DatumKreiranja, 'DD.MM.YYYY') AS DatumKreiranja,
               k.Naziv AS Komitent, v.Model,
               JSON_VALUE(v.TehnickiPodaci, '$.baterijaKWh' RETURNING NUMBER) AS BaterijaKWh,
               JSON_VALUE(v.TehnickiPodaci, '$.dometKm'     RETURNING NUMBER) AS DometKm
        FROM RadniNalog rn
        JOIN Komitent k ON k.SifraKomitenta = rn.SifraKomitenta
        JOIN Vozilo   v ON v.BrojSasije     = rn.BrojSasije
        WHERE JSON_VALUE(v.TehnickiPodaci, '$.gorivo') = :gorivo
        ORDER BY rn.DatumKreiranja DESC
        FETCH FIRST 20 ROWS ONLY
    """
    bind = {"gorivo": gorivo}
    cols, rows, err = db.fetchall(sql, bind)
    if err:
        return jsonify({"greska": err, "sql": sql, "bind": bind, "kolone": None, "redovi": None})
    ser_rows = [[_ser(v2) for v2 in row] for row in rows]
    return jsonify({"greska": None, "sql": sql, "bind": bind, "kolone": cols, "redovi": ser_rows, "redova": len(rows)})


# --- Deo 4b: Vektorska pretraga ---

@app.get("/api/deo4/vec-status")
def deo4_vec_status():
    sql_kol = """
        SELECT column_name, data_type
        FROM user_tab_columns
        WHERE table_name = 'RADNINALOG' AND column_name = 'EMBEDDING'
    """
    sql_idx = """
        SELECT index_name, index_type, status
        FROM user_indexes
        WHERE index_name = 'RN_EMBEDDING_IDX'
    """
    sql_trg = """
        SELECT trigger_name, trigger_type, triggering_event, status
        FROM user_triggers
        WHERE trigger_name = 'TRG_RN_BU_OPIS_EMBEDDING'
    """
    _, kol_rows, _ = db.fetchall(sql_kol)
    _, idx_rows, _ = db.fetchall(sql_idx)
    _, trg_rows, _ = db.fetchall(sql_trg)
    return jsonify({
        "embedding_kolona": {
            "naziv": kol_rows[0][0] if kol_rows else "EMBEDDING",
            "tip": kol_rows[0][1] if kol_rows else "VECTOR",
        },
        "indeks": {
            "naziv": idx_rows[0][0] if idx_rows else None,
            "tip": idx_rows[0][1] if idx_rows else None,
            "status": idx_rows[0][2] if idx_rows else None,
        },
        "triger": {
            "naziv": trg_rows[0][0] if trg_rows else None,
            "tip": trg_rows[0][1] if trg_rows else None,
            "dogadjaj": trg_rows[0][2] if trg_rows else None,
            "status": trg_rows[0][3] if trg_rows else None,
        },
    })


@app.get("/api/deo4/vec-nalozi")
def deo4_vec_nalozi():
    cols = recnik.kolone("RADNINALOG")
    pk_set = set(recnik.primarni_kljuc("RADNINALOG"))
    select_str = ", ".join(_build_select_parts(cols))
    sql = (
        f"SELECT {select_str} FROM RADNINALOG "
        "WHERE BROJNALOGA BETWEEN 1001 AND 1007 ORDER BY BROJNALOGA"
    )
    _, rows, err = db.fetchall(sql)
    if err:
        return jsonify({"greska": err, "sql": sql})
    return jsonify({
        "kolone": [{"naziv": c[0], "tip": c[1], "nullable": c[2], "pk": c[0] in pk_set} for c in cols],
        "redovi": [_ser_red(row, cols) for row in rows],
        "greska": None, "sql": sql, "bind": {},
    })


@app.post("/api/deo4/pretraga")
def deo4_pretraga():
    body = request.json or {}
    tekst = (body.get("tekst") or "").strip()
    if not tekst:
        return jsonify({"greska": "Tekst je prazan", "sql": "", "bind": {}, "kolone": None, "redovi": None})
    v = emb_mod.napravi_vektor(tekst)
    sql = """
        SELECT rn.BrojNaloga, rn.OpisNeispravnosti,
               ROUND(VECTOR_DISTANCE(rn.Embedding, :upit_vektor, COSINE), 3) AS udaljenost
        FROM RadniNalog rn
        WHERE rn.Embedding IS NOT NULL
        ORDER BY VECTOR_DISTANCE(rn.Embedding, :upit_vektor, COSINE)
        FETCH APPROX FIRST 10 ROWS ONLY WITH TARGET ACCURACY 90
    """
    cols, rows, err = db.fetchall(sql, {"upit_vektor": v})
    sql_prikaz = sql.replace(":upit_vektor", "[vektor 384 dim]")
    bind_prikaz = {"upit_vektor": "[vektor 384 dim]"}
    if err:
        return jsonify({"greska": err, "sql": sql_prikaz, "bind": bind_prikaz, "kolone": None, "redovi": None})
    ser_rows = [[_ser(v2) for v2 in row] for row in rows]
    return jsonify({
        "greska": None, "sql": sql_prikaz, "bind": bind_prikaz,
        "kolone": cols, "redovi": ser_rows, "redova": len(rows),
    })


if __name__ == "__main__":
    app.run(debug=True, use_reloader=False, threaded=False, port=5000)
