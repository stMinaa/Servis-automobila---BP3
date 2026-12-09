"""
Recnik podataka – citanje metapodataka iz Oracle recnika.
Sve funkcije koriste fetchall iz db.py i kesirane rezultate
(baza se ne menja tokom rada aplikacije).
"""
from db import fetchall

# ── Kategorije tabela za prikaz na pocetnoj stranici ─────────────────────────
# Sve tabele ostaju u bazi i aplikaciji; ovo je samo vizuelna podela.

GLAVNE_TABELE = frozenset({
    "RADNINALOG", "DEONALOGA", "OPERACIJANALOGA",
    "RACUN", "STAVKARACUNA",
    "VRSTASTANJA", "KONSTATOVANOSTANJE",
    "OPREMA", "PRIMLJENAOPREMA",
    "ZAPISNIK", "ZAPISNIKNAPOMENE",
    "VOZILO", "GARANCIJSKIZAHTEV",
    "AVANSNIRACUN", "PREDRACUN", "KOMITENT",
    "ZAPISNIKPUN",          # pogled
})

FK_TABELE = frozenset({
    "RADNIK", "ROBA", "ROBAUSLUGA", "USLUGA", "MESTO", "STAVKAPREDRACUNA",
})

_KAT_REDOSLED = {"glavna": 0, "fk": 1, "ostale": 2}


def kategorija(ime):
    u = ime.upper()
    if u in GLAVNE_TABELE:
        return "glavna"
    if u in FK_TABELE:
        return "fk"
    return "ostale"


def _sortiraj(lista):
    return sorted(lista, key=lambda x: (_KAT_REDOSLED[kategorija(x)], x))


# ─────────────────────────────────────────────────────────────────────────────

_tabele_cache = None
_pogledi_cache = None


def tabele():
    """Lista korisnickih tabela kao stringovi (za validaciju i CRUD)."""
    global _tabele_cache
    if _tabele_cache is None:
        _, rows, _ = fetchall(
            "SELECT table_name FROM user_tables "
            "WHERE table_name NOT LIKE 'VECTOR$%' "
            "  AND table_name NOT LIKE 'DR$%' "
            "  AND table_name NOT LIKE 'BIN$%' "
            "ORDER BY table_name"
        )
        _tabele_cache = [r[0] for r in rows]
    return _tabele_cache


def pogledi():
    """Lista korisnickih pogleda kao stringovi (za validaciju i CRUD)."""
    global _pogledi_cache
    if _pogledi_cache is None:
        _, rows, _ = fetchall(
            "SELECT view_name FROM user_views ORDER BY view_name"
        )
        _pogledi_cache = [r[0] for r in rows]
    return _pogledi_cache


def tabele_s_kategorijom():
    """Lista tabela kao [{ime, kategorija}], sortirano: glavna → fk → ostale."""
    return [{"ime": t, "kategorija": kategorija(t)} for t in _sortiraj(tabele())]


def pogledi_s_kategorijom():
    """Lista pogleda kao [{ime, kategorija}], sortirano."""
    return [{"ime": p, "kategorija": kategorija(p)} for p in _sortiraj(pogledi())]


def kolone(ime_tabele):
    """Vraca listu (column_name, data_type, nullable) za datu tabelu ili pogled."""
    _, rows, _ = fetchall(
        "SELECT column_name, data_type, nullable "
        "FROM user_tab_columns "
        "WHERE table_name = :t "
        "ORDER BY column_id",
        {"t": ime_tabele.upper()},
    )
    return rows or []


def primarni_kljuc(ime_tabele):
    """Vraca listu kolona koje cine PK. Za ZapisnikPun vraca ['BROJZAPISNIKA']."""
    if ime_tabele.upper() == "ZAPISNIKPUN":
        return ["BROJZAPISNIKA"]
    _, rows, _ = fetchall(
        "SELECT cc.column_name "
        "FROM user_constraints c "
        "JOIN user_cons_columns cc "
        "  ON cc.constraint_name = c.constraint_name "
        "WHERE c.table_name = :t "
        "  AND c.constraint_type = 'P' "
        "ORDER BY cc.position",
        {"t": ime_tabele.upper()},
    )
    return [r[0] for r in rows]
