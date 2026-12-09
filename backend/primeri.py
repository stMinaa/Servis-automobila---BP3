# primeri.py – podaci za stranicu "Kaskade pre/posle"
# Svaki primer odgovara jednoj ruti: /denorm/<id>

PRIMERI = [
    # ── A2: DeoNaloga ────────────────────────────────────────────────────────
    {
        "id": "deo-naloga",
        "naziv": "DeoNaloga",
        "naslov": "DeoNaloga – pre-join",
        "opis": "Dodata kolona [BrojPredracuna] iz RadniNalog. "
                "Zavisnost: BrojNaloga → BrojPredracuna (narušena 2NF).",
        "tabele": [
            {
                "uloga": "izvor", "ime": "RADNINALOG",
                "kol_kopija": ["BROJPREDRACUNA"],
                "filter_kol": "BROJNALOGA", "filter_min": 1001, "filter_max": 1007,
            },
            {
                "uloga": "kopija", "ime": "DEONALOGA",
                "kol_kopija": ["BROJPREDRACUNA"],
                "filter_kol": "BROJNALOGA", "filter_min": 1001, "filter_max": 1007,
            },
        ],
        "trigeri": [
            {
                "tabela": "DEONALOGA", "tip": "BEFORE INSERT", "kolona": "BROJPREDRACUNA",
                "potreban": True,
                "opis": "Kopira BrojPredracuna iz RadniNalog pri unosu novog dela naloga; "
                        "ako nalog ne postoji – ORA-20003.",
                "naziv": "TRG_DN_BI",
            },
            {
                "tabela": "DEONALOGA", "tip": "BEFORE UPDATE", "kolona": "BROJPREDRACUNA · BROJNALOGA",
                "potreban": True,
                "opis": "Zabranjuje direktnu izmenu kopije (ORA-20002) i dela PK (ORA-20001); "
                        "propušta kad je pkg_denorm.g_kaskada = TRUE.",
                "naziv": "TRG_DN_BU_ZABRANA",
            },
            {
                "tabela": "RADNINALOG", "tip": "AFTER UPDATE OF BROJPREDRACUNA", "kolona": "BROJPREDRACUNA",
                "potreban": True,
                "opis": "Kaskada: pri promeni BrojPredracuna u RadniNalog, "
                        "postavlja g_kaskada=TRUE, ažurira DeoNaloga i OperacijaNaloga, "
                        "pa vraća g_kaskada=FALSE.",
                "naziv": "TRG_RN_AU_PREDRACUN",
            },
            {
                "tabela": "RADNINALOG", "tip": "DELETE", "kolona": "BROJNALOGA",
                "potreban": False,
                "opis": "Oracle FK RESTRICT automatski blokira brisanje roditelja dok ima zavisnih zapisa.",
                "naziv": None, "razlog": "RESTRICT – FK_DN_NALOG",
            },
        ],
        "ostali_trigeri": ["TRG_ON_BI", "TRG_ON_BU_ZABRANA"],
        "probe": [
            {
                "id": "dn-1", "triger": "TRG_DN_BI", "tip": "ok",
                "naziv": "Novi deo naloga → triger automatski kopira BrojPredracuna",
                "sql": (
                    "INSERT INTO DeoNaloga\n"
                    "  (BrojNaloga, RedniBroj, Kolicina, Cena, Ugradjen, SifraRobe,\n"
                    "   RedniBrojStavkePredracuna)\n"
                    "VALUES (1002, 3, 1, 6500, 'N', 103, 2)"
                ),
                "ocekivano": "1 red unet; triger postavio BrojPredracuna = 2",
            },
            {
                "id": "dn-2", "triger": "TRG_DN_BI", "tip": "ok",
                "naziv": "Nalog bez predračuna → triger kopira NULL",
                "sql": (
                    "INSERT INTO DeoNaloga\n"
                    "  (BrojNaloga, RedniBroj, Kolicina, Cena, Ugradjen, SifraRobe)\n"
                    "VALUES (1004, 2, 1, 1200, 'D', 101)"
                ),
                "ocekivano": "1 red unet; BrojPredracuna = NULL (nalog 1004 nema predračun)",
            },
            {
                "id": "dn-3", "triger": "TRG_DN_BI", "tip": "greska",
                "naziv": "Nalog koji ne postoji → triger proverava i odbija unos",
                "sql": (
                    "INSERT INTO DeoNaloga\n"
                    "  (BrojNaloga, RedniBroj, Kolicina, Cena, Ugradjen, SifraRobe)\n"
                    "VALUES (99999, 1, 1, 100, 'N', 101)"
                ),
                "ocekivano": "ORA-20003: Radni nalog 99999 ne postoji.",
            },
            {
                "id": "dn-4", "triger": "TRG_DN_BU_ZABRANA", "tip": "greska",
                "naziv": "Direktna izmena kopije BrojPredracuna → triger blokira",
                "sql": "UPDATE DeoNaloga SET BrojPredracuna = 1\nWHERE BrojNaloga = 1005 AND RedniBroj = 1",
                "ocekivano": "ORA-20002: direktna izmena BrojPredracuna nije dozvoljena",
            },
            {
                "id": "dn-5", "triger": "TRG_DN_BU_ZABRANA", "tip": "greska",
                "naziv": "Izmena dela ključa (BrojNaloga) → triger blokira",
                "sql": "UPDATE DeoNaloga SET BrojNaloga = 9999\nWHERE BrojNaloga = 1007 AND RedniBroj = 1",
                "ocekivano": "ORA-20001: BrojNaloga je deo primarnog ključa",
            },
            {
                "id": "dn-6", "triger": "TRG_DN_BU_ZABRANA", "tip": "ok",
                "naziv": "Izmena obične kolone (Ugradjen) → triger ne reaguje, prolazi",
                "sql": "UPDATE DeoNaloga SET Ugradjen = 'D'\nWHERE BrojNaloga = 1007 AND RedniBroj = 1",
                "ocekivano": "1 red izmenjen; zabrana ne reaguje (Ugradjen nije kopija ni PK)",
            },
            {
                "id": "dn-7", "triger": "TRG_RN_AU_PREDRACUN", "tip": "ok",
                "naziv": "Promena BrojPredracuna u izvoru → kaskada ažurira DeoNaloga i OperacijaNaloga",
                "sql": "UPDATE RadniNalog SET BrojPredracuna = 2\nWHERE BrojNaloga = 1003",
                "ocekivano": "1 red izmenjen; DeoNaloga i OperacijaNaloga za nalog 1003 → BrojPredracuna = 2",
            },
            {
                "id": "dn-8", "triger": "TRG_RN_AU_PREDRACUN", "tip": "greska",
                "naziv": "Kaskada bi narušila CHECK ograničenje na DeoNaloga → pada cela operacija",
                "sql": "UPDATE RadniNalog SET BrojPredracuna = NULL\nWHERE BrojNaloga = 1001",
                "ocekivano": "ORA-02290: CHK_DEO_PREDRACUN – deo ima stavku predračuna, ne može biti NULL",
            },
            {
                "id": "dn-zas", "triger": "TRG_DN_BU_ZABRANA", "tip": "greska",
                "naziv": "Kaskada puca (1. korak) → zastavica pada na FALSE → direktna izmena i dalje blokirana (2. korak)",
                "sql": (
                    "-- Naredba 1: kaskada puca (ORA-02290), pkg_denorm.g_kaskada → FALSE\n"
                    "UPDATE RadniNalog SET BrojPredracuna = NULL WHERE BrojNaloga = 1001;\n"
                    "-- Naredba 2: zastavica FALSE → TRG_DN_BU_ZABRANA blokira direktnu izmenu\n"
                    "UPDATE DeoNaloga SET BrojPredracuna = 2 WHERE BrojNaloga = 1001"
                ),
                "ocekivano": (
                    "Naredba 1: ORA-02290 – zastavica pada na FALSE u EXCEPTION handleru\n"
                    "Naredba 2: ORA-20002 – zastavica FALSE, zabrana aktivna"
                ),
            },
            {
                "id": "dn-del", "triger": None, "tip": "greska",
                "naziv": "Brisanje naloga koji ima zavisne zapise → FK automatski blokira",
                "sql": "DELETE FROM RadniNalog WHERE BrojNaloga = 1001",
                "ocekivano": "ORA-02292: FK_RAC_NALOG – zavisni zapisi u Racun blokiraju brisanje",
            },
        ],
    },

    # ── A1: OperacijaNaloga ───────────────────────────────────────────────────
    {
        "id": "operacija-naloga",
        "naziv": "OperacijaNaloga",
        "naslov": "OperacijaNaloga – pre-join",
        "opis": "Dodata kolona [BrojPredracuna] iz RadniNalog. "
                "Isti kaskadni triger kao kod DeoNaloga (TRG_RN_AU_PREDRACUN).",
        "tabele": [
            {
                "uloga": "izvor", "ime": "RADNINALOG",
                "kol_kopija": ["BROJPREDRACUNA"],
                "filter_kol": "BROJNALOGA", "filter_min": 1001, "filter_max": 1007,
            },
            {
                "uloga": "kopija", "ime": "OPERACIJANALOGA",
                "kol_kopija": ["BROJPREDRACUNA"],
                "filter_kol": "BROJNALOGA", "filter_min": 1001, "filter_max": 1007,
            },
        ],
        "trigeri": [
            {
                "tabela": "OPERACIJANALOGA", "tip": "BEFORE INSERT", "kolona": "BROJPREDRACUNA",
                "potreban": True,
                "opis": "Kopira BrojPredracuna iz RadniNalog pri unosu; ako nalog ne postoji – ORA-20003.",
                "naziv": "TRG_ON_BI",
            },
            {
                "tabela": "OPERACIJANALOGA", "tip": "BEFORE UPDATE",
                "kolona": "BROJPREDRACUNA · BROJNALOGA",
                "potreban": True,
                "opis": "Zabranjuje direktnu izmenu kopije (ORA-20002) i dela PK (ORA-20001).",
                "naziv": "TRG_ON_BU_ZABRANA",
            },
            {
                "tabela": "RADNINALOG", "tip": "AFTER UPDATE OF BROJPREDRACUNA", "kolona": "BROJPREDRACUNA",
                "potreban": True,
                "opis": "Isti triger kao za DeoNaloga – kaskada ažurira i OperacijaNaloga.",
                "naziv": "TRG_RN_AU_PREDRACUN",
            },
            {
                "tabela": "RADNINALOG", "tip": "DELETE", "kolona": "BROJNALOGA",
                "potreban": False,
                "opis": "FK RESTRICT – Oracle blokira brisanje.",
                "naziv": None, "razlog": "RESTRICT – FK_ON_NALOG",
            },
        ],
        "ostali_trigeri": ["TRG_DN_BI", "TRG_DN_BU_ZABRANA"],
        "probe": [
            {
                "id": "on-1", "triger": "TRG_ON_BI", "tip": "ok",
                "naziv": "Operacija za nalog bez predračuna → triger kopira NULL",
                "sql": (
                    "INSERT INTO OperacijaNaloga\n"
                    "  (BrojNaloga, RedniBroj, CenaRadnoSata, Izvrsena, SifraUsluge)\n"
                    "VALUES (1004, 2, 2500, 'N', 201)"
                ),
                "ocekivano": "1 red unet; BrojPredracuna = NULL (nalog 1004 nema predračun)",
            },
            {
                "id": "on-2", "triger": "TRG_ON_BI", "tip": "greska",
                "naziv": "Nalog koji ne postoji → triger proverava i odbija unos",
                "sql": (
                    "INSERT INTO OperacijaNaloga\n"
                    "  (BrojNaloga, RedniBroj, CenaRadnoSata, Izvrsena, SifraUsluge)\n"
                    "VALUES (99999, 1, 2500, 'N', 201)"
                ),
                "ocekivano": "ORA-20003: Radni nalog 99999 ne postoji.",
            },
            {
                "id": "on-3", "triger": "TRG_ON_BU_ZABRANA", "tip": "greska",
                "naziv": "Direktna izmena kopije BrojPredracuna → triger blokira",
                "sql": (
                    "UPDATE OperacijaNaloga SET BrojPredracuna = 1\n"
                    "WHERE BrojNaloga = 1005 AND RedniBroj = 1"
                ),
                "ocekivano": "ORA-20002: direktna izmena BrojPredracuna nije dozvoljena",
            },
            {
                "id": "on-4", "triger": "TRG_ON_BU_ZABRANA", "tip": "greska",
                "naziv": "Izmena dela ključa (BrojNaloga) → triger blokira",
                "sql": (
                    "UPDATE OperacijaNaloga SET BrojNaloga = 9999\n"
                    "WHERE BrojNaloga = 1006 AND RedniBroj = 1"
                ),
                "ocekivano": "ORA-20001: BrojNaloga je deo primarnog ključa",
            },
            {
                "id": "on-5", "triger": "TRG_ON_BU_ZABRANA", "tip": "ok",
                "naziv": "Izmena obične kolone (Izvrsena) → triger ne reaguje, prolazi",
                "sql": (
                    "UPDATE OperacijaNaloga SET Izvrsena = 'D'\n"
                    "WHERE BrojNaloga = 1007 AND RedniBroj = 1"
                ),
                "ocekivano": "1 red izmenjen; zabrana ne reaguje",
            },
            {
                "id": "on-6", "triger": "TRG_RN_AU_PREDRACUN", "tip": "ok",
                "naziv": "Promena BrojPredracuna u izvoru → kaskada ažurira i OperacijaNaloga",
                "sql": "UPDATE RadniNalog SET BrojPredracuna = 2\nWHERE BrojNaloga = 1003",
                "ocekivano": "1 red izmenjen; OperacijaNaloga za nalog 1003 → BrojPredracuna = 2",
            },
            {
                "id": "on-del", "triger": None, "tip": "greska",
                "naziv": "Brisanje naloga koji ima zavisne zapise → FK automatski blokira",
                "sql": "DELETE FROM RadniNalog WHERE BrojNaloga = 1001",
                "ocekivano": "ORA-02292: FK_RAC_NALOG – zavisni zapisi blokiraju brisanje",
            },
        ],
    },

    # ── A6: StavkaRacuna ─────────────────────────────────────────────────────
    {
        "id": "stavka-racuna",
        "naziv": "StavkaRačuna",
        "naslov": "StavkaRačuna – pre-join",
        "opis": "Dodata kolona [BrojNaloga] iz Racun. "
                "Zavisnost: BrojRacuna → BrojNaloga (narušena 2NF).",
        "tabele": [
            {
                "uloga": "izvor", "ime": "RACUN",
                "kol_kopija": ["BROJNALOGA"],
                "filter_kol": "BROJRACUNA", "filter_min": 5001, "filter_max": 5006,
            },
            {
                "uloga": "kopija", "ime": "STAVKARACUNA",
                "kol_kopija": ["BROJNALOGA"],
                "filter_kol": "BROJRACUNA", "filter_min": 5001, "filter_max": 5006,
            },
        ],
        "trigeri": [
            {
                "tabela": "STAVKARACUNA", "tip": "BEFORE INSERT", "kolona": "BROJNALOGA",
                "potreban": True,
                "opis": "Kopira BrojNaloga iz Racun pri unosu stavke; ako račun ne postoji – ORA-20003.",
                "naziv": "TRG_SR_BI",
            },
            {
                "tabela": "STAVKARACUNA", "tip": "BEFORE UPDATE",
                "kolona": "BROJNALOGA · BROJRACUNA",
                "potreban": True,
                "opis": "Zabranjuje direktnu izmenu kopije (ORA-20002) i dela PK (ORA-20001).",
                "naziv": "TRG_SR_BU_ZABRANA",
            },
            {
                "tabela": "RACUN", "tip": "AFTER UPDATE OF BROJNALOGA", "kolona": "BROJNALOGA",
                "potreban": True,
                "opis": "Kaskada: pri promeni BrojNaloga u Racun, ažurira kopije u svim stavkama.",
                "naziv": "TRG_RAC_AU_NALOG",
            },
            {
                "tabela": "RACUN", "tip": "DELETE", "kolona": "BROJRACUNA",
                "potreban": False,
                "opis": "FK RESTRICT – Oracle blokira brisanje računa dok ima stavki.",
                "naziv": None, "razlog": "RESTRICT – FK_SR_RACUN",
            },
        ],
        "ostali_trigeri": ["TRG_SR_IZNOSI", "TRG_RAC_BU_IZNOSI_ZABRANA"],
        "probe": [
            {
                "id": "sr-1", "triger": "TRG_SR_BI", "tip": "ok",
                "naziv": "Nova stavka → triger automatski kopira BrojNaloga iz Racun",
                "sql": (
                    "INSERT INTO StavkaRacuna\n"
                    "  (BrojRacuna, RedniBroj, Kolicina, Cena, RabatProcenat, StopaPDV, SifraRU)\n"
                    "VALUES (5003, 5, 1, 1500, 0, 20, 'SU-05')"
                ),
                "ocekivano": "1 red unet; BrojNaloga kopiran iz Racun 5003",
            },
            {
                "id": "sr-2", "triger": "TRG_SR_BI", "tip": "greska",
                "naziv": "Račun koji ne postoji → triger proverava i odbija unos",
                "sql": (
                    "INSERT INTO StavkaRacuna\n"
                    "  (BrojRacuna, RedniBroj, Kolicina, Cena, RabatProcenat, StopaPDV, SifraRU)\n"
                    "VALUES (99999, 1, 1, 100, 0, 20, 'SU-01')"
                ),
                "ocekivano": "ORA-20003: Račun 99999 ne postoji.",
            },
            {
                "id": "sr-3", "triger": "TRG_SR_BU_ZABRANA", "tip": "greska",
                "naziv": "Direktna izmena kopije BrojNaloga → triger blokira",
                "sql": (
                    "UPDATE StavkaRacuna SET BrojNaloga = 1\n"
                    "WHERE BrojRacuna = 5001 AND RedniBroj = 1"
                ),
                "ocekivano": "ORA-20002: direktna izmena BrojNaloga nije dozvoljena",
            },
            {
                "id": "sr-4", "triger": "TRG_SR_BU_ZABRANA", "tip": "greska",
                "naziv": "Izmena dela ključa (BrojRacuna) → triger blokira",
                "sql": (
                    "UPDATE StavkaRacuna SET BrojRacuna = 9999\n"
                    "WHERE BrojRacuna = 5001 AND RedniBroj = 1"
                ),
                "ocekivano": "ORA-20001: BrojRacuna je deo primarnog ključa",
            },
            {
                "id": "sr-5", "triger": "TRG_SR_BU_ZABRANA", "tip": "ok",
                "naziv": "Izmena obične kolone (Kolicina) → triger ne reaguje, prolazi",
                "sql": (
                    "UPDATE StavkaRacuna SET Kolicina = 2\n"
                    "WHERE BrojRacuna = 5001 AND RedniBroj = 1"
                ),
                "ocekivano": "1 red izmenjen; zabrana ne reaguje",
            },
            {
                "id": "sr-6", "triger": "TRG_RAC_AU_NALOG", "tip": "ok",
                "naziv": "Promena BrojNaloga u Racun → kaskada ažurira sve stavke tog računa",
                "sql": "UPDATE Racun SET BrojNaloga = 1003\nWHERE BrojRacuna = 5004",
                "ocekivano": "1 red izmenjen; StavkaRacuna za račun 5004 → BrojNaloga = 1003",
            },
            {
                "id": "sr-del", "triger": None, "tip": "greska",
                "naziv": "Brisanje računa koji ima stavke → FK automatski blokira",
                "sql": "DELETE FROM Racun WHERE BrojRacuna = 5001",
                "ocekivano": "ORA-02292: FK_SR_RACUN – stavke blokiraju brisanje računa",
            },
        ],
    },

    # ── B1+B2: Zapisnik ───────────────────────────────────────────────────────
    {
        "id": "zapisnik",
        "naziv": "Zapisnik",
        "naslov": "Zapisnik – denormalizovani nazivi",
        "opis": "B1: [NazivStanja] iz VrstaStanja u KonstatovanoStanje. "
                "B2: [NazivOpreme] iz Oprema u PrimljenaOprema. Narušena 2NF (parcijalna zavisnost od dela PK).",
        "tabele_per_red": 2,
        "tabele": [
            {
                "uloga": "izvor", "ime": "VRSTASTANJA",
                "kol_kopija": ["NAZIV"],
                "filter_kol": "SIFRASTANJA", "filter_min": 1, "filter_max": 10,
            },
            {
                "uloga": "kopija", "ime": "KONSTATOVANOSTANJE",
                "kol_kopija": ["NAZIVSTANJA"],
                "filter_kol": "BROJZAPISNIKA", "filter_min": 1, "filter_max": 3,
            },
            {
                "uloga": "izvor", "ime": "OPREMA",
                "kol_kopija": ["NAZIV"],
                "filter_kol": "SIFRAOPREME", "filter_min": 1, "filter_max": 10,
            },
            {
                "uloga": "kopija", "ime": "PRIMLJENAOPREMA",
                "kol_kopija": ["NAZIVOPREME"],
                "filter_kol": "BROJZAPISNIKA", "filter_min": 1, "filter_max": 3,
            },
        ],
        "trigeri": [
            # B1
            {
                "tabela": "KONSTATOVANOSTANJE", "tip": "BEFORE INSERT", "kolona": "NAZIVSTANJA",
                "potreban": True,
                "opis": "Kopira Naziv iz VrstaStanja; ORA-20003 ako vrsta stanja ne postoji.",
                "naziv": "TRG_KS_BI",
            },
            {
                "tabela": "KONSTATOVANOSTANJE", "tip": "BEFORE UPDATE",
                "kolona": "NAZIVSTANJA · SIFRASTANJA",
                "potreban": True,
                "opis": "Zabranjuje direktnu izmenu kopije (ORA-20002) i dela PK (ORA-20001).",
                "naziv": "TRG_KS_BU_ZABRANA",
            },
            {
                "tabela": "VRSTASTANJA", "tip": "AFTER UPDATE OF NAZIV", "kolona": "NAZIV",
                "potreban": True,
                "opis": "Kaskada: pri promeni Naziv u VrstaStanja, ažurira NazivStanja u KonstatovanoStanje.",
                "naziv": "TRG_VS_AU_NAZIV",
            },
            {
                "tabela": "VRSTASTANJA", "tip": "DELETE", "kolona": "SIFRASTANJA",
                "potreban": False,
                "opis": "FK RESTRICT – Oracle blokira brisanje vrste stanja dok ima konstatacija.",
                "naziv": None, "razlog": "RESTRICT – FK_KS_VRSTA",
            },
            # B2
            {
                "tabela": "PRIMLJENAOPREMA", "tip": "BEFORE INSERT", "kolona": "NAZIVOPREME",
                "potreban": True,
                "opis": "Kopira Naziv iz Oprema; ORA-20003 ako oprema ne postoji.",
                "naziv": "TRG_PO_BI",
            },
            {
                "tabela": "PRIMLJENAOPREMA", "tip": "BEFORE UPDATE",
                "kolona": "NAZIVOPREME · SIFRAOPREME",
                "potreban": True,
                "opis": "Zabranjuje direktnu izmenu kopije (ORA-20002) i dela PK (ORA-20001).",
                "naziv": "TRG_PO_BU_ZABRANA",
            },
            {
                "tabela": "OPREMA", "tip": "AFTER UPDATE OF NAZIV", "kolona": "NAZIV",
                "potreban": True,
                "opis": "Kaskada: pri promeni Naziv u Oprema, ažurira NazivOpreme u PrimljenaOprema.",
                "naziv": "TRG_OPR_AU_NAZIV",
            },
            {
                "tabela": "OPREMA", "tip": "DELETE", "kolona": "SIFRAOPREME",
                "potreban": False,
                "opis": "FK RESTRICT – Oracle blokira brisanje opreme dok je primljenaoprema upućuje.",
                "naziv": None, "razlog": "RESTRICT – FK_PO_OPREMA",
            },
        ],
        "ostali_trigeri": ["TRG_ZAPISNIKPUN_INS"],
        "probe": [
            # B1
            {
                "id": "ks-1", "triger": "TRG_KS_BI", "tip": "ok",
                "naziv": "B1 · Nova konstatacija → triger kopira NazivStanja iz VrstaStanja",
                "sql": (
                    "INSERT INTO KonstatovanoStanje (BrojZapisnika, SifraStanja, Vrednost)\n"
                    "VALUES (1, 3, 'Dobro')"
                ),
                "ocekivano": "1 red unet; NazivStanja kopiran iz VrstaStanja (SifraStanja = 3)",
            },
            {
                "id": "ks-2", "triger": "TRG_KS_BI", "tip": "greska",
                "naziv": "B1 · Vrsta stanja ne postoji → triger proverava i odbija",
                "sql": (
                    "INSERT INTO KonstatovanoStanje (BrojZapisnika, SifraStanja, Vrednost)\n"
                    "VALUES (1, 99999, 'Test')"
                ),
                "ocekivano": "ORA-20003: Vrsta stanja 99999 ne postoji.",
            },
            {
                "id": "ks-3", "triger": "TRG_KS_BU_ZABRANA", "tip": "greska",
                "naziv": "B1 · Direktna izmena NazivStanja → triger blokira",
                "sql": (
                    "UPDATE KonstatovanoStanje SET NazivStanja = 'Test'\n"
                    "WHERE BrojZapisnika = 1 AND SifraStanja = 1"
                ),
                "ocekivano": "ORA-20002: direktna izmena NazivStanja nije dozvoljena",
            },
            {
                "id": "ks-4", "triger": "TRG_VS_AU_NAZIV", "tip": "ok",
                "naziv": "B1 · Promena naziva u VrstaStanja → kaskada ažurira sve konstatacije",
                "sql": "UPDATE VrstaStanja SET Naziv = 'Oštećeno – izmenjen naziv'\nWHERE SifraStanja = 2",
                "ocekivano": "1 red izmenjen; NazivStanja u KonstatovanoStanje (SifraStanja=2) ažuriran",
            },
            {
                "id": "ks-del", "triger": None, "tip": "greska",
                "naziv": "B1 · Brisanje vrste stanja koja se koristi → FK blokira",
                "sql": "DELETE FROM VrstaStanja WHERE SifraStanja = 1",
                "ocekivano": "ORA-02292: FK_KS_VRSTA – konstatacije blokiraju brisanje",
            },
            # B2
            {
                "id": "po-1", "triger": "TRG_PO_BI", "tip": "ok",
                "naziv": "B2 · Nova primljena oprema → triger kopira NazivOpreme iz Oprema",
                "sql": (
                    "INSERT INTO PrimljenaOprema (BrojZapisnika, SifraOpreme, Kolicina)\n"
                    "VALUES (1, 4, 1)"
                ),
                "ocekivano": "1 red unet; NazivOpreme kopiran iz Oprema (SifraOpreme = 4)",
            },
            {
                "id": "po-2", "triger": "TRG_PO_BI", "tip": "greska",
                "naziv": "B2 · Oprema ne postoji → triger proverava i odbija",
                "sql": (
                    "INSERT INTO PrimljenaOprema (BrojZapisnika, SifraOpreme, Kolicina)\n"
                    "VALUES (1, 99999, 1)"
                ),
                "ocekivano": "ORA-20003: Oprema 99999 ne postoji.",
            },
            {
                "id": "po-3", "triger": "TRG_PO_BU_ZABRANA", "tip": "greska",
                "naziv": "B2 · Direktna izmena NazivOpreme → triger blokira",
                "sql": (
                    "UPDATE PrimljenaOprema SET NazivOpreme = 'Test'\n"
                    "WHERE BrojZapisnika = 1 AND SifraOpreme = 1"
                ),
                "ocekivano": "ORA-20002: direktna izmena NazivOpreme nije dozvoljena",
            },
            {
                "id": "po-4", "triger": "TRG_OPR_AU_NAZIV", "tip": "ok",
                "naziv": "B2 · Promena naziva u Oprema → kaskada ažurira sve primljene",
                "sql": "UPDATE Oprema SET Naziv = 'Akumulator – izmenjen'\nWHERE SifraOpreme = 1",
                "ocekivano": "1 red izmenjen; NazivOpreme u PrimljenaOprema (SifraOpreme=1) ažuriran",
            },
            {
                "id": "po-del", "triger": None, "tip": "greska",
                "naziv": "B2 · Brisanje opreme koja se koristi → FK blokira",
                "sql": "DELETE FROM Oprema WHERE SifraOpreme = 1",
                "ocekivano": "ORA-02292: FK_PO_OPREMA – PrimljenaOprema blokira brisanje",
            },
        ],
    },

    # ── F1: GarancijskiZahtev ─────────────────────────────────────────────────
    {
        "id": "garancija",
        "naziv": "DatumPočetkaGarancije",
        "naslov": "GarancijskiZahtev – dvostepena kaskada",
        "opis": "Dodata kolona [DatumPocetkaGarancije] iz Vozilo (preko RadniNalog.BrojSasije). "
                "Dvostepena tranzitivna zavisnost: BrojZahteva → BrojNaloga → BrojSasije → DatumPocetkaGarancije.",
        "tabele_per_red": 3,
        "tabele": [
            {
                "uloga": "izvor", "ime": "VOZILO",
                "kol_kopija": ["DATUMPOCETKAGARANCIJE"],
                "filter_kol": None, "filter_min": None, "filter_max": None,
            },
            {
                "uloga": "posrednik", "ime": "RADNINALOG",
                "kol_kopija": ["BROJSASIJE"],
                "filter_kol": "BROJNALOGA", "filter_min": 1001, "filter_max": 1007,
            },
            {
                "uloga": "kopija", "ime": "GARANCIJSKIZAHTEV",
                "kol_kopija": ["DATUMPOCETKAGARANCIJE"],
                "filter_kol": "BROJZAHTEVA", "filter_min": 1, "filter_max": 10,
            },
        ],
        "trigeri": [
            {
                "tabela": "GARANCIJSKIZAHTEV",
                "tip": "BEFORE INSERT OR UPDATE OF BROJNALOGA",
                "kolona": "DATUMPOCETKAGARANCIJE",
                "potreban": True,
                "opis": "Kopira DatumPocetkaGarancije iz Vozilo (via RadniNalog.BrojSasije) "
                        "pri unosu ili promeni naloga; ORA-20003 ako nalog ne postoji.",
                "naziv": "TRG_GZ_BIU",
            },
            {
                "tabela": "GARANCIJSKIZAHTEV", "tip": "BEFORE UPDATE",
                "kolona": "DATUMPOCETKAGARANCIJE",
                "potreban": True,
                "opis": "Zabranjuje direktnu izmenu kopije (ORA-20002).",
                "naziv": "TRG_GZ_BU_ZABRANA",
            },
            {
                "tabela": "RADNINALOG", "tip": "AFTER UPDATE OF BROJSASIJE", "kolona": "BROJSASIJE",
                "potreban": True,
                "opis": "Kaskada 1. nivo: pri promeni BrojSasije u RadniNalog, "
                        "ažurira DatumPocetkaGarancije u svim zahtevima tog naloga.",
                "naziv": "TRG_RN_AU_SASIJA",
            },
            {
                "tabela": "VOZILO", "tip": "AFTER UPDATE OF DATUMPOCETKAGARANCIJE",
                "kolona": "DATUMPOCETKAGARANCIJE",
                "potreban": True,
                "opis": "Kaskada 2. nivo: pri promeni datuma garancije u Vozilo, "
                        "ažurira sve zahteve svih naloga sa tom šasijom.",
                "naziv": "TRG_VOZ_AU_GARANCIJA",
            },
            {
                "tabela": "VOZILO", "tip": "DELETE", "kolona": "BROJSASIJE",
                "potreban": False,
                "opis": "FK RESTRICT – Oracle blokira brisanje vozila dok ima naloga.",
                "naziv": None, "razlog": "RESTRICT – FK_RN_VOZILO",
            },
        ],
        "ostali_trigeri": [],
        "probe": [
            {
                "id": "gz-1", "triger": "TRG_GZ_BIU", "tip": "ok",
                "naziv": "Novi zahtev → triger kopira datum garancije iz vozila (via šasija naloga)",
                "sql": (
                    "INSERT INTO GarancijskiZahtev\n"
                    "  (BrojZahteva, DatumIzdavanja, KvarKomentar, BrojNaloga)\n"
                    "VALUES (5, TO_DATE('01.11.2026', 'DD.MM.YYYY'), 'Test kvar', 1005)"
                ),
                "ocekivano": "1 red unet; DatumPocetkaGarancije kopiran iz Vozilo "
                             "( nalog 1005 → šasija WF0XXXGCDX1234567 )",
            },
            {
                "id": "gz-2", "triger": "TRG_GZ_BIU", "tip": "greska",
                "naziv": "Nalog koji ne postoji → triger proverava i odbija",
                "sql": (
                    "INSERT INTO GarancijskiZahtev\n"
                    "  (BrojZahteva, DatumIzdavanja, KvarKomentar, BrojNaloga)\n"
                    "VALUES (5, TO_DATE('01.11.2026', 'DD.MM.YYYY'), 'Test', 99999)"
                ),
                "ocekivano": "ORA-20003: Radni nalog 99999 ne postoji.",
            },
            {
                "id": "gz-3", "triger": "TRG_GZ_BU_ZABRANA", "tip": "greska",
                "naziv": "Direktna izmena datuma garancije u zahtevu → triger blokira",
                "sql": (
                    "UPDATE GarancijskiZahtev\n"
                    "  SET DatumPocetkaGarancije = TO_DATE('01.01.2020', 'DD.MM.YYYY')\n"
                    "WHERE BrojZahteva = 1"
                ),
                "ocekivano": "ORA-20002: direktna izmena DatumPocetkaGarancije nije dozvoljena",
            },
            {
                "id": "gz-4", "triger": "TRG_RN_AU_SASIJA", "tip": "ok",
                "naziv": "Promena šasije naloga → kaskada ažurira datum garancije u zahtevu (1. nivo)",
                "sql": (
                    "UPDATE RadniNalog SET BrojSasije = 'VF1RFB00X12345678'\n"
                    "WHERE BrojNaloga = 1004"
                ),
                "ocekivano": "1 red izmenjen; GarancijskiZahtev 2 (BrojNaloga=1004) "
                             "→ DatumPocetkaGarancije iz novog vozila",
            },
            {
                "id": "gz-5", "triger": "TRG_VOZ_AU_GARANCIJA", "tip": "ok",
                "naziv": "Promena datuma garancije vozila → kaskada ažurira sve zahteve vezane za to vozilo (2. nivo)",
                "sql": (
                    "UPDATE Vozilo\n"
                    "  SET DatumPocetkaGarancije = TO_DATE('01.01.2024', 'DD.MM.YYYY')\n"
                    "WHERE BrojSasije = 'VF1RFB00X12345678'"
                ),
                "ocekivano": "1 red izmenjen; GarancijskiZahtev 1 (BrojNaloga=1002) "
                             "→ DatumPocetkaGarancije = 01.01.2024",
            },
            {
                "id": "gz-del", "triger": None, "tip": "greska",
                "naziv": "Brisanje vozila koje se koristi u nalogu → FK blokira",
                "sql": "DELETE FROM Vozilo WHERE BrojSasije = 'VF1RFB00X12345678'",
                "ocekivano": "ORA-02292: FK_RN_VOZILO – nalozi blokiraju brisanje vozila",
            },
        ],
    },

    # ── G2: AvansniRacun ──────────────────────────────────────────────────────
    {
        "id": "avans",
        "naziv": "AvansniRačun – Komitent",
        "naslov": "AvansniRačun – pre-join",
        "opis": "Dodata kolona [SifraKomitenta] iz RadniNalog. "
                "Tranzitivna zavisnost: BrojAvansnog → BrojNaloga → SifraKomitenta (narušena 3NF).",
        "tabele": [
            {
                "uloga": "izvor", "ime": "RADNINALOG",
                "kol_kopija": ["SIFRAKOMITENTA"],
                "filter_kol": "BROJNALOGA", "filter_min": 1001, "filter_max": 1007,
            },
            {
                "uloga": "kopija", "ime": "AVANSNIRACUN",
                "kol_kopija": ["SIFRAKOMITENTA"],
                "filter_kol": "BROJAVANSNOGRACUNA", "filter_min": 7001, "filter_max": 7010,
            },
        ],
        "trigeri": [
            {
                "tabela": "AVANSNIRACUN",
                "tip": "BEFORE INSERT OR UPDATE OF BROJNALOGA",
                "kolona": "SIFRAKOMITENTA",
                "potreban": True,
                "opis": "Kopira SifraKomitenta iz RadniNalog pri unosu ili promeni naloga; "
                        "ORA-20003 ako nalog ne postoji.",
                "naziv": "TRG_AR_BIU",
            },
            {
                "tabela": "AVANSNIRACUN", "tip": "BEFORE UPDATE", "kolona": "SIFRAKOMITENTA",
                "potreban": True,
                "opis": "Zabranjuje direktnu izmenu kopije (ORA-20002).",
                "naziv": "TRG_AR_BU_ZABRANA",
            },
            {
                "tabela": "RADNINALOG", "tip": "AFTER UPDATE OF SIFRAKOMITENTA",
                "kolona": "SIFRAKOMITENTA",
                "potreban": True,
                "opis": "Kaskada: pri promeni komitenta u RadniNalog, ažurira kopiju u AvansniRacun.",
                "naziv": "TRG_RN_AU_KOMITENT",
            },
            {
                "tabela": "RADNINALOG", "tip": "DELETE", "kolona": "BROJNALOGA",
                "potreban": False,
                "opis": "FK RESTRICT – Oracle blokira brisanje naloga dok ima avansa.",
                "naziv": None, "razlog": "RESTRICT – FK_AR_NALOG",
            },
        ],
        "ostali_trigeri": [],
        "probe": [
            {
                "id": "ar-1", "triger": "TRG_AR_BIU", "tip": "ok",
                "naziv": "Novi avans → triger kopira SifraKomitenta iz naloga",
                "sql": (
                    "INSERT INTO AvansniRacun (BrojAvansnog, DatumIzdavanja, BrojNaloga)\n"
                    "VALUES (7004, TO_DATE('01.11.2026', 'DD.MM.YYYY'), 1003)"
                ),
                "ocekivano": "1 red unet; SifraKomitenta = 2 (kopirana iz RadniNalog 1003)",
            },
            {
                "id": "ar-2", "triger": "TRG_AR_BIU", "tip": "ok",
                "naziv": "Promena naloga u avansu → triger ponovo kopira SifraKomitenta novog naloga",
                "sql": (
                    "UPDATE AvansniRacun SET BrojNaloga = 1003\n"
                    "WHERE BrojAvansnog = 7001"
                ),
                "ocekivano": "1 red izmenjen; SifraKomitenta = 2 (kopirana iz novog naloga 1003)",
            },
            {
                "id": "ar-3", "triger": "TRG_AR_BIU", "tip": "greska",
                "naziv": "Nalog koji ne postoji → triger proverava i odbija",
                "sql": (
                    "INSERT INTO AvansniRacun (BrojAvansnog, DatumIzdavanja, BrojNaloga)\n"
                    "VALUES (7004, TO_DATE('01.11.2026', 'DD.MM.YYYY'), 99999)"
                ),
                "ocekivano": "ORA-20003: Radni nalog 99999 ne postoji.",
            },
            {
                "id": "ar-4", "triger": "TRG_AR_BU_ZABRANA", "tip": "greska",
                "naziv": "Direktna izmena SifraKomitenta → triger blokira",
                "sql": (
                    "UPDATE AvansniRacun SET SifraKomitenta = 99\n"
                    "WHERE BrojAvansnog = 7001"
                ),
                "ocekivano": "ORA-20002: direktna izmena SifraKomitenta nije dozvoljena",
            },
            {
                "id": "ar-5", "triger": "TRG_RN_AU_KOMITENT", "tip": "ok",
                "naziv": "Promena komitenta u izvoru (RadniNalog) → kaskada ažurira SifraKomitenta u avansu",
                "sql": "UPDATE RadniNalog SET SifraKomitenta = 3\nWHERE BrojNaloga = 1002",
                "ocekivano": "1 red izmenjen; AvansniRacun 7001 (BrojNaloga=1002) → SifraKomitenta = 3",
            },
            {
                "id": "ar-del", "triger": None, "tip": "greska",
                "naziv": "Brisanje naloga koji ima avansni račun → FK blokira",
                "sql": "DELETE FROM RadniNalog WHERE BrojNaloga = 1002",
                "ocekivano": "ORA-02292: FK_AR_NALOG – AvansniRacun 7001 blokira brisanje",
            },
        ],
    },
]
