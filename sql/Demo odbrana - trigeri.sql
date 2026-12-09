-- =====================================================================
--  SERVIS AUTOMOBILA – DEMONSTRACIJA TRIGERA (odbrana, poglavlje 3.2)
-- =====================================================================
--  Kako se koristi:
--   * Konekcija SERVIS u SQL Developer-u.
--   * Naredbe pokretati JEDNU PO JEDNU sa Ctrl + Enter.
--   * "KAŽEM:"     = šta se objašnjava pre/posle naredbe
--   * "OČEKIVANO:" = šta treba da se vidi na ekranu
--   * Svaki deo se završava sa ROLLBACK – baza ostaje nepromenjena,
--     pa se demo može ponavljati.
--
--  Obrazac za svaku denormalizaciju (3 koraka):
--   1) UNOS     – kopija se popunjava sama (BEFORE INSERT triger)
--   2) ZABRANA  – ručna izmena kopije se odbija (BEFORE UPDATE triger)
--   3) KASKADA  – izmena izvora se prenosi na kopiju (AFTER UPDATE triger)
-- =====================================================================

ALTER SESSION SET NLS_DATE_FORMAT = 'DD.MM.YYYY';


-- =====================================================================
-- DEO 0 – PREGLED OKRUŽENJA
-- =====================================================================
-- KAŽEM: Baza je implementirana u Oracle AI Database 26ai Free, u šemi
--        SERVIS. Za 7 denormalizacija napravljen je 21 triger i paket
--        pkg_denorm sa globalnom promenljivom g_kaskada.

SELECT table_name, trigger_name, triggering_event, status
  FROM user_triggers
 ORDER BY table_name, trigger_name;
-- OČEKIVANO: 21 red, svi ENABLED.

-- KAŽEM: g_kaskada je zastavica. Kaskadni triger je podiže dok menja
--        kopiju, a triger zabrane odbija izmenu samo kada je spuštena –
--        tako sistem sme da menja kopiju, a korisnik ne.
SELECT text FROM user_source WHERE name = 'PKG_DENORM' ORDER BY line;


-- =====================================================================
-- DEO 1 – A2: DeoNaloga.BrojPredracuna (pre-join, 2NF)
-- =====================================================================
-- KAŽEM: BrojPredracuna je spušten iz RadniNalog u DeoNaloga da bi par
--        (BrojPredracuna, RedniBrojStavkePredracuna) postao spoljni ključ
--        ka StavkaPredracuna. Kopija mora uvek biti jednaka predračunu naloga.

-- 1.1 UNOS – u INSERT-u NE navodimo BrojPredracuna
INSERT INTO DeoNaloga (BrojNaloga, RedniBroj, Kolicina, Cena, Ugradjen, SifraRobe, RedniBrojStavkePredracuna)
VALUES (1002, 1, 1, 6500, 'N', 103, 2);          -- nalog 1002 ima predračun 2
INSERT INTO DeoNaloga (BrojNaloga, RedniBroj, Kolicina, Cena, Ugradjen, SifraRobe)
VALUES (1004, 1, 1, 1200, 'D', 101);             -- nalog 1004 nema predračun

SELECT BrojNaloga, RedniBroj, BrojPredracuna, RedniBrojStavkePredracuna
  FROM DeoNaloga WHERE BrojNaloga IN (1002, 1004);
-- OČEKIVANO: 1002 -> 2,  1004 -> (null).  Triger trg_dn_bi je popunio kopiju.

-- 1.2 ZABRANA
UPDATE DeoNaloga SET BrojPredracuna = 1 WHERE BrojNaloga = 1002;
-- OČEKIVANO: ORA-20002 (trg_dn_bu_zabrana)

-- 1.3 KASKADA – nalogu 1003 dodeljujemo predračun 2
SELECT 'Deo' AS tabela, BrojNaloga, RedniBroj, BrojPredracuna FROM DeoNaloga       WHERE BrojNaloga = 1003
UNION ALL
SELECT 'Operacija',     BrojNaloga, RedniBroj, BrojPredracuna FROM OperacijaNaloga WHERE BrojNaloga = 1003;
-- OČEKIVANO (PRE): (null)

UPDATE RadniNalog SET BrojPredracuna = 2 WHERE BrojNaloga = 1003;

SELECT 'Deo' AS tabela, BrojNaloga, RedniBroj, BrojPredracuna FROM DeoNaloga       WHERE BrojNaloga = 1003
UNION ALL
SELECT 'Operacija',     BrojNaloga, RedniBroj, BrojPredracuna FROM OperacijaNaloga WHERE BrojNaloga = 1003;
-- OČEKIVANO (POSLE): 2 i u DeoNaloga i u OperacijaNaloga.
-- KAŽEM: Jedan triger (trg_rn_au_predracun) održava obe kopije – A2 i A1.

-- 1.4 KASKADA KOJA NE SME DA USPE + zastavica posle greške
-- KAŽEM: Delovi naloga 1001 pokazuju na stavke predračuna 1. Uklanjanje
--        predračuna bi ostavilo stavku bez predračuna – CHECK to odbija.
UPDATE RadniNalog SET BrojPredracuna = NULL WHERE BrojNaloga = 1001;
-- OČEKIVANO: ORA-02290 CHK_DEO_PREDRACUN, kroz TRG_RN_AU_PREDRACUN

UPDATE DeoNaloga SET BrojPredracuna = 2 WHERE BrojNaloga = 1001;
-- OČEKIVANO: ORA-20002
-- KAŽEM: Zabrana i dalje važi – blok EXCEPTION u kaskadnom trigeru
--        spušta zastavicu i kada kaskada pukne.

ROLLBACK;


-- =====================================================================
-- DEO 2 – A1: OperacijaNaloga.BrojPredracuna (pre-join, 2NF)
-- =====================================================================
-- KAŽEM: Isti razlog i isti obrazac kao A2; kaskada je prikazana u 1.3.

-- 2.1 UNOS
INSERT INTO OperacijaNaloga (BrojNaloga, RedniBroj, CenaRadnogSata, Izvrsena, SifraUsluge, SifraRadnika)
VALUES (1001, 2, 3000, 'N', 203, 2);

SELECT BrojNaloga, RedniBroj, BrojPredracuna FROM OperacijaNaloga WHERE BrojNaloga = 1001;
-- OČEKIVANO: oba reda -> 1

-- 2.2 ZABRANA (kopija i deo PK)
UPDATE OperacijaNaloga SET BrojPredracuna = 2 WHERE BrojNaloga = 1001;   -- ORA-20002
UPDATE OperacijaNaloga SET BrojNaloga = 1002  WHERE BrojNaloga = 1004;   -- ORA-20001

ROLLBACK;


-- =====================================================================
-- DEO 3 – A6: StavkaRacuna.BrojNaloga (pre-join, 2NF)
-- =====================================================================
-- KAŽEM: BrojNaloga je spušten iz Racun u StavkaRacuna, pa stavka ima
--        dva spoljna ključa: ka OperacijaNaloga i ka DeoNaloga. Račun ne
--        može naplatiti nešto čega nema na nalogu.

-- 3.1 UNOS
INSERT INTO StavkaRacuna (BrojRacuna, RedniBroj, Kolicina, Cena, SifraRU, RedniBrojOperacije)
VALUES (5001, 4, 0.5, 3000, 201, 1);

SELECT BrojRacuna, RedniBroj, BrojNaloga, RedniBrojOperacije, RedniBrojDela
  FROM StavkaRacuna WHERE BrojRacuna = 5001;
-- OČEKIVANO: sve stavke, i nova, imaju BrojNaloga = 1001

-- 3.2 FK koji je omogućila kopija – nalog 1001 nema deo 9
INSERT INTO StavkaRacuna (BrojRacuna, RedniBroj, Kolicina, Cena, SifraRU, RedniBrojDela)
VALUES (5001, 5, 1, 500, 103, 9);
-- OČEKIVANO: ORA-02291 FK_SR_DEO

-- 3.3 ZABRANA
UPDATE StavkaRacuna SET BrojNaloga = 1003 WHERE BrojRacuna = 5001;       -- ORA-20002

-- 3.4 KASKADA KOJA USPEVA – račun 5002 sa naloga 1003 na nalog 1001
UPDATE Racun SET BrojNaloga = 1001 WHERE BrojRacuna = 5002;
SELECT BrojRacuna, RedniBroj, BrojNaloga FROM StavkaRacuna WHERE BrojRacuna = 5002;
-- OČEKIVANO: obe stavke -> 1001

ROLLBACK;

-- 3.5 KASKADA KOJA NE SME DA USPE – račun 5001 na nalog 1003
-- KAŽEM: Stavka 3 naplaćuje deo 2, a nalog 1003 nema deo 2.
UPDATE Racun SET BrojNaloga = 1003 WHERE BrojRacuna = 5001;
-- OČEKIVANO: ORA-02291 FK_SR_DEO, kroz TRG_RAC_AU_NALOG; izmena poništena

ROLLBACK;


-- =====================================================================
-- DEO 4 – B1: KonstatovanoStanje.NazivStanja (pre-join, 2NF)
-- =====================================================================
-- KAŽEM: Kopira se opisni podatak (naziv), da bi se zapisnik štampao
--        bez spajanja sa šifarnikom VrstaStanja.

-- 4.1 UNOS
INSERT INTO VrstaStanja VALUES (4, 'Stanje guma');
INSERT INTO KonstatovanoStanje (BrojZapisnika, SifraStanja, Vrednost) VALUES (1, 4, 'Zimske, 5 mm');

SELECT * FROM KonstatovanoStanje WHERE BrojZapisnika = 1 ORDER BY SifraStanja;
-- OČEKIVANO: red 4 ima NazivStanja = 'Stanje guma'

-- 4.2 ZABRANA
UPDATE KonstatovanoStanje SET NazivStanja = 'X' WHERE SifraStanja = 1;   -- ORA-20002

-- 4.3 KASKADA
UPDATE VrstaStanja SET Naziv = 'Pređena kilometraža' WHERE SifraStanja = 2;

SELECT vs.SifraStanja, vs.Naziv AS izvor, ks.NazivStanja AS kopija
  FROM VrstaStanja vs JOIN KonstatovanoStanje ks ON ks.SifraStanja = vs.SifraStanja;
-- OČEKIVANO: u svakom redu izvor = kopija

ROLLBACK;


-- =====================================================================
-- DEO 5 – B2: PrimljenaOprema.NazivOpreme (pre-join, 2NF)
-- =====================================================================
-- KAŽEM: Isti obrazac kao B1, nad šifarnikom Oprema.

-- 5.1 UNOS
INSERT INTO PrimljenaOprema (BrojZapisnika, SifraOpreme, Kolicina) VALUES (1, 4, 1);

SELECT * FROM PrimljenaOprema WHERE BrojZapisnika = 1 ORDER BY SifraOpreme;
-- OČEKIVANO: red 4 ima NazivOpreme = 'Sajla za vuču'

-- 5.2 ZABRANA (kopija i deo PK)
UPDATE PrimljenaOprema SET NazivOpreme = 'X' WHERE SifraOpreme = 1;      -- ORA-20002
UPDATE PrimljenaOprema SET SifraOpreme = 4  WHERE SifraOpreme = 2;       -- ORA-20001

-- 5.3 KASKADA
UPDATE Oprema SET Naziv = 'Rezervni točak (pun)' WHERE SifraOpreme = 1;

SELECT o.SifraOpreme, o.Naziv AS izvor, po.NazivOpreme AS kopija
  FROM Oprema o JOIN PrimljenaOprema po ON po.SifraOpreme = o.SifraOpreme;
-- OČEKIVANO: u svakom redu izvor = kopija

ROLLBACK;


-- =====================================================================
-- DEO 6 – F1: GarancijskiZahtev.DatumPocetkaGarancije (pre-join kroz 2 nivoa, 3NF)
-- =====================================================================
-- KAŽEM: Datum se nalazi dva nivoa iznad:
--        GarancijskiZahtev -> RadniNalog -> Vozilo.
--        Zato kopiju održavaju 4 trigera: nad zahtevom (unos/promena naloga),
--        zabrana, nad nalogom (promena vozila) i nad vozilom (promena datuma).

-- 6.1 UNOS – nalog 1001 je Golf (garancija od 15.03.2024)
INSERT INTO GarancijskiZahtev (BrojZahteva, DatumIzdavanja, KvarKomentar, BrojNaloga)
VALUES (3, DATE '2026-10-05', 'Demo zahtev', 1001);

SELECT BrojZahteva, BrojNaloga, DatumPocetkaGarancije FROM GarancijskiZahtev WHERE BrojZahteva = 3;
-- OČEKIVANO: 15.03.2024

-- 6.2 PROMENA NALOGA NA ZAHTEVU – nalog 1003 je Punto (nema garanciju)
UPDATE GarancijskiZahtev SET BrojNaloga = 1003 WHERE BrojZahteva = 3;
SELECT BrojZahteva, BrojNaloga, DatumPocetkaGarancije FROM GarancijskiZahtev WHERE BrojZahteva = 3;
-- OČEKIVANO: (null) – triger je ponovo prošao put nalog -> vozilo

-- 6.3 ZABRANA
UPDATE GarancijskiZahtev SET DatumPocetkaGarancije = DATE '2020-01-01' WHERE BrojZahteva = 1;   -- ORA-20002

-- 6.4 KASKADA (1. nivo) – nalogu 1004 menjamo vozilo: Golf -> Clio
SELECT BrojZahteva, BrojNaloga, DatumPocetkaGarancije FROM GarancijskiZahtev WHERE BrojNaloga = 1004;
-- OČEKIVANO (PRE): 15.03.2024

UPDATE RadniNalog SET BrojSasije = 'VF1RFB00X12345678' WHERE BrojNaloga = 1004;

SELECT BrojZahteva, BrojNaloga, DatumPocetkaGarancije FROM GarancijskiZahtev WHERE BrojNaloga = 1004;
-- OČEKIVANO (POSLE): 01.06.2025

-- 6.5 KASKADA (2. nivo) – Clio dobija novi datum početka garancije
UPDATE Vozilo SET DatumPocetkaGarancije = DATE '2025-07-01'
 WHERE BrojSasije = 'VF1RFB00X12345678';

SELECT gz.BrojZahteva, gz.BrojNaloga, rn.BrojSasije, gz.DatumPocetkaGarancije
  FROM GarancijskiZahtev gz JOIN RadniNalog rn ON rn.BrojNaloga = gz.BrojNaloga
 ORDER BY gz.BrojZahteva;
-- OČEKIVANO: zahtevi 1 i 2 (oba sada za Clio) -> 01.07.2025
-- KAŽEM: Jedna izmena vozila promenila je zahteve preko različitih naloga.

ROLLBACK;


-- =====================================================================
-- DEO 7 – G2: AvansniRacun.SifraKomitenta (short-circuit key, 3NF)
-- =====================================================================
-- KAŽEM: Prečica: avansni račun dobija direktan spoljni ključ ka
--        Komitent, bez puta preko RadniNalog. Kolona je NOT NULL, a
--        ipak se ne navodi pri unosu – BEFORE triger je popuni pre
--        provere ograničenja.

-- 7.1 UNOS
INSERT INTO AvansniRacun (BrojAvansnogRacuna, DatumIzdavanja, SifraMesta, BrojNaloga)
VALUES (7002, DATE '2026-10-05', 1, 1001);

SELECT BrojAvansnogRacuna, BrojNaloga, SifraKomitenta FROM AvansniRacun ORDER BY 1;
-- OČEKIVANO: 7002 -> 1

-- 7.2 PROMENA NALOGA
UPDATE AvansniRacun SET BrojNaloga = 1003 WHERE BrojAvansnogRacuna = 7002;
SELECT BrojAvansnogRacuna, BrojNaloga, SifraKomitenta FROM AvansniRacun WHERE BrojAvansnogRacuna = 7002;
-- OČEKIVANO: 7002 -> 2

-- 7.3 ZABRANA
UPDATE AvansniRacun SET SifraKomitenta = 3 WHERE BrojAvansnogRacuna = 7001;   -- ORA-20002

-- 7.4 KASKADA – nalogu 1002 se menja naručilac (4 -> 1)
UPDATE RadniNalog SET SifraKomitenta = 1 WHERE BrojNaloga = 1002;
SELECT BrojAvansnogRacuna, BrojNaloga, SifraKomitenta FROM AvansniRacun WHERE BrojNaloga = 1002;
-- OČEKIVANO: 7001 -> 1

ROLLBACK;


-- =====================================================================
-- DEO 8 – BRISANJE IZVORA (RESTRICT, bez trigera)
-- =====================================================================
-- KAŽEM: Za DELETE na izvornim tabelama trigeri nisu potrebni – Oracle
--        spoljni ključ podrazumevano radi kao RESTRICT.
DELETE FROM RadniNalog WHERE BrojNaloga = 1001;                        -- ORA-02292
DELETE FROM Oprema WHERE SifraOpreme = 1;                              -- ORA-02292

ROLLBACK;


-- =====================================================================
-- DEO 9 – ZAVRŠNA PROVERA KONZISTENTNOSTI
-- =====================================================================
-- KAŽEM: Za svaku kopiju brojim redove u kojima se razlikuje od izvora.
--        DECODE tretira dva NULL-a kao jednaka.
SELECT 'DeoNaloga' AS kopija, COUNT(*) AS neslaganja
  FROM DeoNaloga d JOIN RadniNalog r ON r.BrojNaloga = d.BrojNaloga
 WHERE DECODE(d.BrojPredracuna, r.BrojPredracuna, 0, 1) = 1
UNION ALL
SELECT 'OperacijaNaloga', COUNT(*)
  FROM OperacijaNaloga o JOIN RadniNalog r ON r.BrojNaloga = o.BrojNaloga
 WHERE DECODE(o.BrojPredracuna, r.BrojPredracuna, 0, 1) = 1
UNION ALL
SELECT 'StavkaRacuna', COUNT(*)
  FROM StavkaRacuna s JOIN Racun r ON r.BrojRacuna = s.BrojRacuna
 WHERE DECODE(s.BrojNaloga, r.BrojNaloga, 0, 1) = 1
UNION ALL
SELECT 'KonstatovanoStanje', COUNT(*)
  FROM KonstatovanoStanje k JOIN VrstaStanja v ON v.SifraStanja = k.SifraStanja
 WHERE DECODE(k.NazivStanja, v.Naziv, 0, 1) = 1
UNION ALL
SELECT 'PrimljenaOprema', COUNT(*)
  FROM PrimljenaOprema p JOIN Oprema o ON o.SifraOpreme = p.SifraOpreme
 WHERE DECODE(p.NazivOpreme, o.Naziv, 0, 1) = 1
UNION ALL
SELECT 'GarancijskiZahtev', COUNT(*)
  FROM GarancijskiZahtev g
  JOIN RadniNalog r ON r.BrojNaloga = g.BrojNaloga
  JOIN Vozilo v     ON v.BrojSasije = r.BrojSasije
 WHERE DECODE(g.DatumPocetkaGarancije, v.DatumPocetkaGarancije, 0, 1) = 1
UNION ALL
SELECT 'AvansniRacun', COUNT(*)
  FROM AvansniRacun a JOIN RadniNalog r ON r.BrojNaloga = a.BrojNaloga
 WHERE DECODE(a.SifraKomitenta, r.SifraKomitenta, 0, 1) = 1;
-- OČEKIVANO: 0 u svih 7 redova.
