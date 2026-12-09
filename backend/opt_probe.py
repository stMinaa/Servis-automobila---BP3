"""Probe za Optimizaciju baze podataka (deo 3) i Unapređenje (deo 4)."""

PROBE_INDEKSI = [
    {
        "id": "i1",
        "objekat": "IX_RN_SASIJA",
        "tip": "ok",
        "naziv": "Tačan BrojSasije → INDEX RANGE SCAN",
        "sql": (
            "EXPLAIN PLAN FOR\n"
            "SELECT BrojNaloga, DatumKreiranja, OpisNeispravnosti\n"
            "FROM RadniNalog WHERE BrojSasije = 'TEST0000000000123';\n"
            "SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY)"
        ),
        "ocekivano": "INDEX RANGE SCAN IX_RN_SASIJA, cost 6",
    },
    {
        "id": "i2",
        "objekat": "IX_RN_SASIJA",
        "tip": "greska",
        "naziv": "Vodeći džoker LIKE '%123' → TABLE FULL",
        "sql": (
            "EXPLAIN PLAN FOR\n"
            "SELECT BrojNaloga, DatumKreiranja, OpisNeispravnosti\n"
            "FROM RadniNalog WHERE BrojSasije LIKE '%123';\n"
            "SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY)"
        ),
        "ocekivano": "TABLE ACCESS FULL (vodeći džoker, indeks ne može da pomogne)",
    },
    {
        "id": "i3",
        "objekat": "IX_RN_DATUM",
        "tip": "ok",
        "naziv": "Opseg >= DATE AND < DATE → INDEX RANGE SCAN",
        "sql": (
            "EXPLAIN PLAN FOR\n"
            "SELECT BrojNaloga FROM RadniNalog\n"
            "WHERE DatumKreiranja >= DATE '2022-03-15'\n"
            "AND DatumKreiranja < DATE '2022-03-16';\n"
            "SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY)"
        ),
        "ocekivano": "INDEX RANGE SCAN IX_RN_DATUM, cost 31",
    },
    {
        "id": "i4",
        "objekat": "IX_RN_DATUM",
        "tip": "greska",
        "naziv": "TRUNC(DatumKreiranja) = DATE → TABLE FULL",
        "sql": (
            "EXPLAIN PLAN FOR\n"
            "SELECT BrojNaloga FROM RadniNalog\n"
            "WHERE TRUNC(DatumKreiranja) = DATE '2022-03-15';\n"
            "SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY)"
        ),
        "ocekivano": "TABLE ACCESS FULL, cost 174 (funkcija nad indeksiranom kolonom poništava indeks)",
    },
    {
        "id": "i5",
        "objekat": "IX_RAC_KOM_DATUM",
        "tip": "ok",
        "naziv": "Tačan datum + komitent → INDEX RANGE SCAN",
        "sql": (
            "EXPLAIN PLAN FOR\n"
            "SELECT BrojRacuna, DatumIzdavanja, BrojNaloga FROM Racun\n"
            "WHERE SifraKomitenta = 3 AND DatumIzdavanja = DATE '2022-03-05';\n"
            "SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY)"
        ),
        "ocekivano": "INDEX RANGE SCAN IX_RAC_KOM_DATUM + TABLE ACCESS BY GLOBAL INDEX ROWID, cost 5",
    },
    {
        "id": "i6",
        "objekat": "IX_RAC_KOM_DATUM",
        "tip": "upozorenje",
        "naziv": "⚠ Mesečni opseg → partition pruning (ne indeks)",
        "sql": (
            "EXPLAIN PLAN FOR\n"
            "SELECT BrojRacuna, DatumIzdavanja, BrojNaloga FROM Racun\n"
            "WHERE SifraKomitenta = 3\n"
            "AND DatumIzdavanja >= DATE '2022-03-01'\n"
            "AND DatumIzdavanja < DATE '2022-04-01';\n"
            "SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY)"
        ),
        "ocekivano": "PARTITION RANGE SINGLE + TABLE ACCESS FULL, cost 16 – posle particionisanja Oracle bira full scan jedne particije (115 redova) umesto globalnog indeks skena",
    },
    {
        "id": "i7",
        "objekat": "IX_RAC_KOM_DATUM",
        "tip": "greska",
        "naziv": "Samo SifraKomitenta (bez datuma) → PARTITION RANGE ALL",
        "sql": (
            "EXPLAIN PLAN FOR\n"
            "SELECT BrojRacuna, DatumIzdavanja, BrojNaloga FROM Racun\n"
            "WHERE SifraKomitenta = 3;\n"
            "SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY)"
        ),
        "ocekivano": "PARTITION RANGE ALL + TABLE ACCESS FULL, cost 84 (1/7 tabele, indeks se ne isplati)",
    },
]

PROBE_HORIZONTALNO = [
    {
        "id": "h1",
        "tip": "ok",
        "naziv": "EXPLAIN 2023 → PARTITION RANGE SINGLE",
        "sql": (
            "EXPLAIN PLAN FOR\n"
            "SELECT BrojRacuna, DatumIzdavanja, SifraKomitenta, BrojNaloga FROM Racun\n"
            "WHERE DatumIzdavanja >= DATE '2023-01-01'\n"
            "AND DatumIzdavanja < DATE '2024-01-01';\n"
            "SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY)"
        ),
        "ocekivano": "PARTITION RANGE SINGLE Pstart=4 Pstop=4, cost 16 (samo particija za 2023)",
    },
    {
        "id": "h2",
        "tip": "greska",
        "naziv": "EXPLAIN bez datuma → PARTITION RANGE ALL",
        "sql": (
            "EXPLAIN PLAN FOR\n"
            "SELECT BrojRacuna FROM Racun WHERE BrojNaloga = 1001;\n"
            "SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY)"
        ),
        "ocekivano": "PARTITION RANGE ALL, cost 84 (nema uslova po ključu particionisanja → sve particije)",
    },
    {
        "id": "h3",
        "tip": "ok",
        "naziv": "COUNT(*) PARTITION FOR 2023",
        "sql": "SELECT COUNT(*) FROM Racun PARTITION FOR (DATE '2023-06-01')",
        "ocekivano": "9125",
    },
    {
        "id": "h4",
        "tip": "ok",
        "naziv": "INSERT red za 2027 → nova particija (ostaje i posle ROLLBACK)",
        "sql": (
            "INSERT INTO Racun (BrojRacuna, DatumIzdavanja, BrojNaloga, SifraKomitenta)\n"
            "VALUES (999999, DATE '2027-03-01', 1001, 1)"
        ),
        "ocekivano": "1 red inserted. ROLLBACK briše red, ali particija za 2027 (DDL) OSTAJE u user_tab_partitions.",
    },
]

PROBE_VERTIKALNO = [
    {
        "id": "v1",
        "tip": "ok",
        "naziv": "INSERT sa napomenama → red u obe tabele",
        "sql": (
            "INSERT INTO ZapisnikPun\n"
            "  (BrojZapisnika, Datum, PosebnaZapazanja, DopunskeNapomene,\n"
            "   RokPlacanja, LiceKojeJeDovezloVozilo, BrojNaloga)\n"
            "VALUES (20100, SYSDATE, 'Ogrebotina leva vrata', 'Akumulator slab',\n"
            "        SYSDATE+15, 'Petar Petrovic', 1004)"
        ),
        "ocekivano": "1 red inserted; triger raspoređuje u Zapisnik + ZapisnikNapomene (obe napomene nisu NULL)",
    },
    {
        "id": "v2",
        "tip": "ok",
        "naziv": "INSERT bez napomena → red samo u Zapisnik",
        "sql": (
            "INSERT INTO ZapisnikPun\n"
            "  (BrojZapisnika, Datum, PosebnaZapazanja, DopunskeNapomene,\n"
            "   RokPlacanja, LiceKojeJeDovezloVozilo, BrojNaloga)\n"
            "VALUES (20101, SYSDATE, NULL, NULL,\n"
            "        SYSDATE+15, 'Ana Anic', 1004)"
        ),
        "ocekivano": "1 red inserted; triger upisuje samo u Zapisnik (napomene NULL → bez reda u ZapisnikNapomene)",
    },
    {
        "id": "v3",
        "tip": "greska",
        "naziv": "INSERT sa postojećim BrojZapisnika → ORA-00001",
        "sql": (
            "INSERT INTO ZapisnikPun\n"
            "  (BrojZapisnika, Datum, RokPlacanja, LiceKojeJeDovezloVozilo, BrojNaloga)\n"
            "VALUES (1, SYSDATE, SYSDATE+15, 'Test', 1001)"
        ),
        "ocekivano": "ORA-00001: unique constraint (SERVIS.PK_ZAPISNIK) violated",
    },
    {
        "id": "v4",
        "tip": "ok",
        "naziv": "UPDATE kolone iz Zapisnik kroz pogled → radi (key-preserved)",
        "sql": (
            "UPDATE ZapisnikPun\n"
            "SET LiceKojeJeDovezloVozilo = 'Marko Markovic'\n"
            "WHERE BrojZapisnika = 36"
        ),
        "ocekivano": "1 red updated – Oracle dozvoljava UPDATE kolone iz key-preserved tabele Zapisnik direktno, bez INSTEAD OF UPDATE trigera",
    },
    {
        "id": "v5",
        "tip": "greska",
        "naziv": "UPDATE PosebnaZapazanja (outer join) → ORA-01763",
        "sql": (
            "UPDATE ZapisnikPun\n"
            "SET PosebnaZapazanja = 'Test izmena'\n"
            "WHERE BrojZapisnika = 36"
        ),
        "ocekivano": "ORA-01763: update or delete involves outer joined table – PosebnaZapazanja je iz ZapisnikNapomene (LEFT JOIN, nije key-preserved)",
    },
    {
        "id": "v6",
        "tip": "ok",
        "naziv": "DELETE kroz pogled → radi + CASCADE ZapisnikNapomene",
        "sql": "DELETE FROM ZapisnikPun WHERE BrojZapisnika = 36",
        "ocekivano": "1 red deleted; Oracle briše red iz Zapisnik (key-preserved), ON DELETE CASCADE briše i ZapisnikNapomene – bez INSTEAD OF DELETE trigera",
    },
    {
        "id": "v7",
        "tip": "greska",
        "naziv": "DELETE BrojZapisnika=1 → ORA-02292 (FK_KS_ZAPISNIK)",
        "sql": "DELETE FROM ZapisnikPun WHERE BrojZapisnika = 1",
        "ocekivano": "ORA-02292: integrity constraint (SERVIS.FK_KS_ZAPISNIK) violated – BrojZapisnika=1 ima dete u KonstatovanoStanje",
    },
    {
        "id": "v8",
        "tip": "greska",
        "naziv": "INSERT u ZapisnikNapomene bez roditeljskog zapisnika → ORA-02291",
        "sql": "INSERT INTO ZapisnikNapomene VALUES (999999999, 'x', 'y')",
        "ocekivano": "ORA-02291: integrity constraint (SERVIS.FK_ZAPNAP_ZAPISNIK) violated - parent key not found",
    },
    {
        "id": "v9",
        "tip": "ok",
        "naziv": "EXPLAIN upita na Zapisnik → TABLE ACCESS FULL cost 71",
        "sql": (
            "EXPLAIN PLAN FOR\n"
            "SELECT BrojZapisnika, Datum, BrojNaloga, RokPlacanja FROM Zapisnik\n"
            "WHERE Datum >= DATE '2022-03-01' AND Datum < DATE '2022-04-01';\n"
            "SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY)"
        ),
        "ocekivano": "TABLE ACCESS FULL ZAPISNIK, cost 71 (pre vertikalnog particionisanja bila bi 684 zbog duže napomene)",
    },
]

PROBE_HCV = [
    {
        "id": "hcv1",
        "objekat": "CHK_TREB_RJ",
        "tip": "ok",
        "naziv": "UPDATE na dozvoljenu RJ → 1 row updated",
        "sql": "UPDATE Trebovanje SET RadnaJedinica = '0312 - RJ Servis Opel' WHERE BrojTrebovanja = 1",
        "ocekivano": "1 row updated",
    },
    {
        "id": "hcv2",
        "objekat": "CHK_TREB_RJ",
        "tip": "greska",
        "naziv": "Nedozvoljena RJ → ORA-02290",
        "sql": "UPDATE Trebovanje SET RadnaJedinica = '0315 - RJ Limarija' WHERE BrojTrebovanja = 1",
        "ocekivano": "ORA-02290: check constraint (SERVIS.CHK_TREB_RJ) violated",
    },
    {
        "id": "hcv3",
        "objekat": "CHK_TREB_RJ",
        "tip": "greska",
        "naziv": "Ista RJ, velika slova → ORA-02290",
        "sql": "UPDATE Trebovanje SET RadnaJedinica = '0311 - RJ SERVIS PEUGEOT' WHERE BrojTrebovanja = 1",
        "ocekivano": "ORA-02290: check constraint (SERVIS.CHK_TREB_RJ) violated (tačno poklapanje, osetljivo na velika/mala slova)",
    },
]

PROBE_SDV = [
    {
        "id": "sdv1",
        "tip": "ok",
        "naziv": "INSERT stavke → sume rastu (9700/1940/11640)",
        "sql": (
            "INSERT INTO StavkaRacuna\n"
            "  (BrojRacuna, RedniBroj, Kolicina, Cena, RabatProcenat, StopaPDV, SifraRU, RedniBrojOperacije)\n"
            "VALUES (5001, 4, 1, 1000, 0, 20, 201, 1);\n"
            "SELECT UkupnaOsnovica, UkupanPDV, UkupanIznos FROM Racun WHERE BrojRacuna = 5001"
        ),
        "ocekivano": "Sume: 9700 / 1940 / 11640 (triger trg_sr_iznosi sabira sve stavke)",
    },
    {
        "id": "sdv2",
        "tip": "ok",
        "naziv": "UPDATE Cena=2000 → sume rastu (10700/2140/12840)",
        "sql": (
            "UPDATE StavkaRacuna SET Cena = 2000 WHERE BrojRacuna = 5001 AND RedniBroj = 4;\n"
            "SELECT UkupnaOsnovica, UkupanPDV, UkupanIznos FROM Racun WHERE BrojRacuna = 5001"
        ),
        "ocekivano": "Sume: 10700 / 2140 / 12840",
    },
    {
        "id": "sdv3",
        "tip": "ok",
        "naziv": "DELETE stavke → sume se vraćaju (8700/1740/10440)",
        "sql": (
            "DELETE FROM StavkaRacuna WHERE BrojRacuna = 5001 AND RedniBroj = 4;\n"
            "SELECT UkupnaOsnovica, UkupanPDV, UkupanIznos FROM Racun WHERE BrojRacuna = 5001"
        ),
        "ocekivano": "Sume: 8700 / 1740 / 10440 (vraćene na originalne vrednosti)",
    },
    {
        "id": "sdv4",
        "tip": "greska",
        "naziv": "Ručna izmena UkupanIznos → ORA-20012",
        "sql": "UPDATE Racun SET UkupanIznos = 5 WHERE BrojRacuna = 5001",
        "ocekivano": "ORA-20012: Ukupni iznosi računa se ne menjaju direktno (računaju se iz stavki).",
    },
    {
        "id": "sdv5",
        "tip": "greska",
        "naziv": "UPDATE BrojRacuna stavke → ORA-20001",
        "sql": "UPDATE StavkaRacuna SET BrojRacuna = 5002 WHERE BrojRacuna = 5001 AND RedniBroj = 1",
        "ocekivano": "ORA-20001: StavkaRacuna.BrojRacuna je deo primarnog ključa i ne može se menjati.",
    },
]

PROBE_JSON = [
    {
        "id": "json-1", "tip": "ok",
        "naziv": "Zameni ceo dokument – elektricni",
        "sql": (
            "UPDATE Vozilo SET TehnickiPodaci = "
            "'{\"gorivo\":\"elektricni\",\"snagaKW\":150,\"baterijaKWh\":77,"
            "\"dometKm\":420,\"menjac\":\"automatski\"}' WHERE Model = 'VW Golf 8'"
        ),
        "ocekivano": "1 row updated",
    },
    {
        "id": "json-2", "tip": "greska",
        "naziv": "Pogrešno gorivo – 'gas'",
        "sql": "UPDATE Vozilo SET TehnickiPodaci = '{\"gorivo\":\"gas\",\"snagaKW\":90}' WHERE Model = 'VW Golf 8'",
        "ocekivano": "ORA-40875: JSON schema validation error",
    },
    {
        "id": "json-3", "tip": "greska",
        "naziv": "Bez polja gorivo",
        "sql": "UPDATE Vozilo SET TehnickiPodaci = '{\"snagaKW\":90}' WHERE Model = 'VW Golf 8'",
        "ocekivano": "ORA-40875: JSON schema validation error",
    },
    {
        "id": "json-4", "tip": "greska",
        "naziv": "snagaKW kao tekst 'devedeset'",
        "sql": "UPDATE Vozilo SET TehnickiPodaci = '{\"gorivo\":\"benzin\",\"snagaKW\":\"devedeset\"}' WHERE Model = 'VW Golf 8'",
        "ocekivano": "ORA-40875: JSON schema validation error",
    },
    {
        "id": "json-5", "tip": "greska",
        "naziv": "Nije JSON",
        "sql": "UPDATE Vozilo SET TehnickiPodaci = 'nije json' WHERE Model = 'VW Golf 8'",
        "ocekivano": "ORA-40441: JSON syntax error",
    },
    {
        "id": "json-6", "tip": "ok",
        "naziv": "Čitanje jednog polja – JSON_VALUE",
        "sql": (
            "SELECT JSON_VALUE(TehnickiPodaci, '$.gorivo') AS gorivo, "
            "JSON_VALUE(TehnickiPodaci, '$.snagaKW' RETURNING NUMBER) AS snagaKW "
            "FROM Vozilo WHERE Model = 'VW Golf 8'"
        ),
        "ocekivano": "vraca gorivo i snagaKW kao skalare",
    },
    {
        "id": "json-7", "tip": "ok",
        "naziv": "Čitanje jednog polja – dot notacija",
        "sql": (
            "SELECT v.TehnickiPodaci.gorivo AS gorivo, v.TehnickiPodaci.snagaKW AS snagaKW "
            "FROM Vozilo v WHERE Model = 'VW Golf 8'"
        ),
        "ocekivano": "isti rezultat kao JSON_VALUE (alias tabele obavezan)",
    },
    {
        "id": "json-8", "tip": "ok",
        "naziv": "JSON_TRANSFORM – SET dometKm = 450",
        "sql": (
            "UPDATE Vozilo SET TehnickiPodaci = JSON_TRANSFORM(TehnickiPodaci, SET '$.dometKm' = 450) "
            "WHERE Model = 'VW Golf 8'"
        ),
        "ocekivano": "1 row updated – menja samo jedno polje",
    },
    {
        "id": "json-9", "tip": "greska",
        "naziv": "JSON_TRANSFORM – SET gorivo = 'gas'",
        "sql": (
            "UPDATE Vozilo SET TehnickiPodaci = JSON_TRANSFORM(TehnickiPodaci, SET '$.gorivo' = 'gas') "
            "WHERE Model = 'VW Golf 8'"
        ),
        "ocekivano": "ORA-40875: JSON schema validation error",
    },
]

_CHK_EMB = (
    "\nSELECT CASE WHEN Embedding IS NULL THEN 'NULL' ELSE '384dim' END AS emb "
    "FROM RadniNalog WHERE BrojNaloga = 1007"
)

_SQL_APPROX = (
    "EXPLAIN PLAN FOR\n"
    "SELECT rn.BrojNaloga, rn.OpisNeispravnosti,\n"
    "       ROUND(VECTOR_DISTANCE(rn.Embedding,\n"
    "         (SELECT Embedding FROM RadniNalog WHERE BrojNaloga = 1007), COSINE), 3) AS udaljenost\n"
    "FROM RadniNalog rn\n"
    "WHERE rn.Embedding IS NOT NULL\n"
    "ORDER BY VECTOR_DISTANCE(rn.Embedding,\n"
    "         (SELECT Embedding FROM RadniNalog WHERE BrojNaloga = 1007), COSINE)\n"
    "FETCH APPROX FIRST 10 ROWS ONLY WITH TARGET ACCURACY 90;\n"
    "SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY)"
)

_SQL_EXACT = (
    "EXPLAIN PLAN FOR\n"
    "SELECT rn.BrojNaloga, rn.OpisNeispravnosti,\n"
    "       ROUND(VECTOR_DISTANCE(rn.Embedding,\n"
    "         (SELECT Embedding FROM RadniNalog WHERE BrojNaloga = 1007), COSINE), 3) AS udaljenost\n"
    "FROM RadniNalog rn\n"
    "WHERE rn.Embedding IS NOT NULL\n"
    "ORDER BY VECTOR_DISTANCE(rn.Embedding,\n"
    "         (SELECT Embedding FROM RadniNalog WHERE BrojNaloga = 1007), COSINE)\n"
    "FETCH EXACT FIRST 10 ROWS ONLY;\n"
    "SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY)"
)

PROBE_VEKTOR = [
    {
        "id": "vec-1", "tip": "ok",
        "naziv": "Promena opisa → Embedding = NULL",
        "sql": "UPDATE RadniNalog SET OpisNeispravnosti = 'Klima ne hladi' WHERE BrojNaloga = 1007;" + _CHK_EMB,
        "ocekivano": "emb = NULL (triger postavio na NULL jer se opis promenio)",
    },
    {
        "id": "vec-2", "tip": "ok",
        "naziv": "Isti opis → Embedding ostaje",
        "sql": "UPDATE RadniNalog SET OpisNeispravnosti = 'Buka iz motora' WHERE BrojNaloga = 1007;" + _CHK_EMB,
        "ocekivano": "emb = 384dim (WHEN NEW.opis = OLD.opis → triger ne okida)",
    },
    {
        "id": "vec-3", "tip": "ok",
        "naziv": "Izmena druge kolone → Embedding ostaje",
        "sql": "UPDATE RadniNalog SET DatumPovratkaVozila = SYSDATE WHERE BrojNaloga = 1007;" + _CHK_EMB,
        "ocekivano": "emb = 384dim (UPDATE OF OpisNeispravnosti – triger ne okida za DatumPovratkaVozila)",
    },
    {
        "id": "vec-4", "tip": "greska",
        "naziv": "Pogrešan broj dimenzija TO_VECTOR('[1,2,3]')",
        "sql": "UPDATE RadniNalog SET Embedding = TO_VECTOR('[1,2,3]') WHERE BrojNaloga = 1007",
        "ocekivano": "ORA-51803: dimension count must match (expected 384 specified 3)",
    },
    {
        "id": "vec-5", "tip": "ok",
        "naziv": "EXPLAIN APPROX – VECTOR INDEX HNSW SCAN",
        "sql": _SQL_APPROX,
        "ocekivano": "VECTOR INDEX HNSW SCAN IN-FILTER  RN_EMBEDDING_IDX",
    },
    {
        "id": "vec-6", "tip": "greska",
        "naziv": "EXPLAIN EXACT – TABLE ACCESS FULL",
        "sql": _SQL_EXACT,
        "ocekivano": "TABLE ACCESS FULL  RADNINALOG (cena ~20000, bez indeksa)",
    },
]
