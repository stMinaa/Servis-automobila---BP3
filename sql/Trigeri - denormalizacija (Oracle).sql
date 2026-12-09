-- =====================================================================
-- Servis automobila – 03. Trigeri za održavanje denormalizovanih kolona
-- =====================================================================
-- Obrazac (prema 2P, poglavlje 05 – Oracle):
--   * BEFORE INSERT / BEFORE UPDATE OF fk  -> popunjava kopiju dodelom u :NEW
--   * AFTER UPDATE OF izvor                -> kaskadno ažurira kopije
--   * BEFORE UPDATE OF kopija / PK kolona  -> zabrana direktne izmene
--   * Paket pkg_denorm.g_kaskada           -> zastavica kojom kaskadni triger
--                                             "propušta" svoju izmenu kroz zabranu
--
-- Kodovi grešaka:
--   -20001  izmena kolone koja je deo primarnog ključa
--   -20002  direktna izmena redundantne (denormalizovane) kolone
--   -20003  izvorni red ne postoji (pogrešan spoljni ključ)
--
-- Zaštita od "mutating table" (ORA-04091): kaskadni triger menja SAMO
-- kopiju, pa se na odredišnoj tabeli aktivira samo triger zabrane (koji ne
-- čita nijednu tabelu), a ne i triger koji čita izvor.
-- =====================================================================

CREATE OR REPLACE PACKAGE pkg_denorm AS
  g_kaskada BOOLEAN := FALSE;
END pkg_denorm;
/


-- =====================================================================
-- A2 / A1: DeoNaloga i OperacijaNaloga – BrojPredracuna (pre-joining, 2NF)
-- =====================================================================

-- T01  DeoNaloga | Insert | DA
CREATE OR REPLACE TRIGGER trg_dn_bi
BEFORE INSERT ON DeoNaloga
FOR EACH ROW
BEGIN
  SELECT BrojPredracuna
    INTO :NEW.BrojPredracuna        -- NULL ako nalog nema predračun
    FROM RadniNalog
   WHERE BrojNaloga = :NEW.BrojNaloga;
EXCEPTION
  WHEN NO_DATA_FOUND THEN
    RAISE_APPLICATION_ERROR(-20003,
      'Radni nalog ' || :NEW.BrojNaloga || ' ne postoji.');
END;
/

-- T02  DeoNaloga | Update BrojNaloga (deo PK) i BrojPredracuna | DA – zabrana
CREATE OR REPLACE TRIGGER trg_dn_bu_zabrana
BEFORE UPDATE OF BrojNaloga, BrojPredracuna ON DeoNaloga
FOR EACH ROW
BEGIN
  IF UPDATING('BrojNaloga') THEN
    RAISE_APPLICATION_ERROR(-20001,
      'DeoNaloga.BrojNaloga je deo primarnog ključa i ne može se menjati.');
  END IF;
  IF UPDATING('BrojPredracuna') AND NOT pkg_denorm.g_kaskada THEN
    RAISE_APPLICATION_ERROR(-20002,
      'DeoNaloga.BrojPredracuna se ne menja direktno (menja se preko RadniNalog).');
  END IF;
END;
/

-- T03  OperacijaNaloga | Insert | DA
CREATE OR REPLACE TRIGGER trg_on_bi
BEFORE INSERT ON OperacijaNaloga
FOR EACH ROW
BEGIN
  SELECT BrojPredracuna
    INTO :NEW.BrojPredracuna
    FROM RadniNalog
   WHERE BrojNaloga = :NEW.BrojNaloga;
EXCEPTION
  WHEN NO_DATA_FOUND THEN
    RAISE_APPLICATION_ERROR(-20003,
      'Radni nalog ' || :NEW.BrojNaloga || ' ne postoji.');
END;
/

-- T04  OperacijaNaloga | Update BrojNaloga (deo PK) i BrojPredracuna | DA – zabrana
CREATE OR REPLACE TRIGGER trg_on_bu_zabrana
BEFORE UPDATE OF BrojNaloga, BrojPredracuna ON OperacijaNaloga
FOR EACH ROW
BEGIN
  IF UPDATING('BrojNaloga') THEN
    RAISE_APPLICATION_ERROR(-20001,
      'OperacijaNaloga.BrojNaloga je deo primarnog ključa i ne može se menjati.');
  END IF;
  IF UPDATING('BrojPredracuna') AND NOT pkg_denorm.g_kaskada THEN
    RAISE_APPLICATION_ERROR(-20002,
      'OperacijaNaloga.BrojPredracuna se ne menja direktno (menja se preko RadniNalog).');
  END IF;
END;
/

-- T05  RadniNalog | Update BrojPredracuna | DA – kaskada u DeoNaloga i OperacijaNaloga
CREATE OR REPLACE TRIGGER trg_rn_au_predracun
AFTER UPDATE OF BrojPredracuna ON RadniNalog
FOR EACH ROW
BEGIN
  pkg_denorm.g_kaskada := TRUE;

  UPDATE DeoNaloga
     SET BrojPredracuna = :NEW.BrojPredracuna
   WHERE BrojNaloga = :NEW.BrojNaloga;

  UPDATE OperacijaNaloga
     SET BrojPredracuna = :NEW.BrojPredracuna
   WHERE BrojNaloga = :NEW.BrojNaloga;

  pkg_denorm.g_kaskada := FALSE;
EXCEPTION
  WHEN OTHERS THEN
    pkg_denorm.g_kaskada := FALSE;   -- zastavica se vraća i kada kaskada ne uspe
    RAISE;
END;
/


-- =====================================================================
-- A6: StavkaRacuna – BrojNaloga (pre-joining, 2NF)
-- =====================================================================

-- T06  StavkaRacuna | Insert | DA
CREATE OR REPLACE TRIGGER trg_sr_bi
BEFORE INSERT ON StavkaRacuna
FOR EACH ROW
BEGIN
  SELECT BrojNaloga
    INTO :NEW.BrojNaloga
    FROM Racun
   WHERE BrojRacuna = :NEW.BrojRacuna;
EXCEPTION
  WHEN NO_DATA_FOUND THEN
    RAISE_APPLICATION_ERROR(-20003,
      'Račun ' || :NEW.BrojRacuna || ' ne postoji.');
END;
/

-- T07  StavkaRacuna | Update BrojRacuna (deo PK) i BrojNaloga | DA – zabrana
CREATE OR REPLACE TRIGGER trg_sr_bu_zabrana
BEFORE UPDATE OF BrojRacuna, BrojNaloga ON StavkaRacuna
FOR EACH ROW
BEGIN
  IF UPDATING('BrojRacuna') THEN
    RAISE_APPLICATION_ERROR(-20001,
      'StavkaRacuna.BrojRacuna je deo primarnog ključa i ne može se menjati.');
  END IF;
  IF UPDATING('BrojNaloga') AND NOT pkg_denorm.g_kaskada THEN
    RAISE_APPLICATION_ERROR(-20002,
      'StavkaRacuna.BrojNaloga se ne menja direktno (menja se preko Racun).');
  END IF;
END;
/

-- T08  Racun | Update BrojNaloga | DA – kaskada u StavkaRacuna
--      (ako stavke ne postoje na novom nalogu, odbijaju ih FK fk_sr_operacija / fk_sr_deo)
CREATE OR REPLACE TRIGGER trg_rac_au_nalog
AFTER UPDATE OF BrojNaloga ON Racun
FOR EACH ROW
BEGIN
  pkg_denorm.g_kaskada := TRUE;

  UPDATE StavkaRacuna
     SET BrojNaloga = :NEW.BrojNaloga
   WHERE BrojRacuna = :NEW.BrojRacuna;

  pkg_denorm.g_kaskada := FALSE;
EXCEPTION
  WHEN OTHERS THEN
    pkg_denorm.g_kaskada := FALSE;
    RAISE;
END;
/


-- =====================================================================
-- B2: PrimljenaOprema – NazivOpreme (pre-joining, 2NF)
-- =====================================================================

-- T09  PrimljenaOprema | Insert | DA
CREATE OR REPLACE TRIGGER trg_po_bi
BEFORE INSERT ON PrimljenaOprema
FOR EACH ROW
BEGIN
  SELECT Naziv
    INTO :NEW.NazivOpreme
    FROM Oprema
   WHERE SifraOpreme = :NEW.SifraOpreme;
EXCEPTION
  WHEN NO_DATA_FOUND THEN
    RAISE_APPLICATION_ERROR(-20003,
      'Oprema sa šifrom ' || :NEW.SifraOpreme || ' ne postoji.');
END;
/

-- T10  PrimljenaOprema | Update SifraOpreme (deo PK) i NazivOpreme | DA – zabrana
CREATE OR REPLACE TRIGGER trg_po_bu_zabrana
BEFORE UPDATE OF SifraOpreme, NazivOpreme ON PrimljenaOprema
FOR EACH ROW
BEGIN
  IF UPDATING('SifraOpreme') THEN
    RAISE_APPLICATION_ERROR(-20001,
      'PrimljenaOprema.SifraOpreme je deo primarnog ključa i ne može se menjati.');
  END IF;
  IF UPDATING('NazivOpreme') AND NOT pkg_denorm.g_kaskada THEN
    RAISE_APPLICATION_ERROR(-20002,
      'PrimljenaOprema.NazivOpreme se ne menja direktno (menja se preko Oprema).');
  END IF;
END;
/

-- T11  Oprema | Update Naziv | DA – kaskada u PrimljenaOprema
CREATE OR REPLACE TRIGGER trg_opr_au_naziv
AFTER UPDATE OF Naziv ON Oprema
FOR EACH ROW
BEGIN
  pkg_denorm.g_kaskada := TRUE;

  UPDATE PrimljenaOprema
     SET NazivOpreme = :NEW.Naziv
   WHERE SifraOpreme = :NEW.SifraOpreme;

  pkg_denorm.g_kaskada := FALSE;
EXCEPTION
  WHEN OTHERS THEN
    pkg_denorm.g_kaskada := FALSE;
    RAISE;
END;
/


-- =====================================================================
-- B1: KonstatovanoStanje – NazivStanja (pre-joining, 2NF)
-- =====================================================================

-- T12  KonstatovanoStanje | Insert | DA
CREATE OR REPLACE TRIGGER trg_ks_bi
BEFORE INSERT ON KonstatovanoStanje
FOR EACH ROW
BEGIN
  SELECT Naziv
    INTO :NEW.NazivStanja
    FROM VrstaStanja
   WHERE SifraStanja = :NEW.SifraStanja;
EXCEPTION
  WHEN NO_DATA_FOUND THEN
    RAISE_APPLICATION_ERROR(-20003,
      'Vrsta stanja sa šifrom ' || :NEW.SifraStanja || ' ne postoji.');
END;
/

-- T13  KonstatovanoStanje | Update SifraStanja (deo PK) i NazivStanja | DA – zabrana
CREATE OR REPLACE TRIGGER trg_ks_bu_zabrana
BEFORE UPDATE OF SifraStanja, NazivStanja ON KonstatovanoStanje
FOR EACH ROW
BEGIN
  IF UPDATING('SifraStanja') THEN
    RAISE_APPLICATION_ERROR(-20001,
      'KonstatovanoStanje.SifraStanja je deo primarnog ključa i ne može se menjati.');
  END IF;
  IF UPDATING('NazivStanja') AND NOT pkg_denorm.g_kaskada THEN
    RAISE_APPLICATION_ERROR(-20002,
      'KonstatovanoStanje.NazivStanja se ne menja direktno (menja se preko VrstaStanja).');
  END IF;
END;
/

-- T14  VrstaStanja | Update Naziv | DA – kaskada u KonstatovanoStanje
CREATE OR REPLACE TRIGGER trg_vs_au_naziv
AFTER UPDATE OF Naziv ON VrstaStanja
FOR EACH ROW
BEGIN
  pkg_denorm.g_kaskada := TRUE;

  UPDATE KonstatovanoStanje
     SET NazivStanja = :NEW.Naziv
   WHERE SifraStanja = :NEW.SifraStanja;

  pkg_denorm.g_kaskada := FALSE;
EXCEPTION
  WHEN OTHERS THEN
    pkg_denorm.g_kaskada := FALSE;
    RAISE;
END;
/


-- =====================================================================
-- F1: GarancijskiZahtev – DatumPocetkaGarancije (pre-joining kroz 2 nivoa, 3NF)
--     put: GarancijskiZahtev -> RadniNalog -> Vozilo
-- =====================================================================

-- T15  GarancijskiZahtev | Insert i Update BrojNaloga | DA
CREATE OR REPLACE TRIGGER trg_gz_biu
BEFORE INSERT OR UPDATE OF BrojNaloga ON GarancijskiZahtev
FOR EACH ROW
BEGIN
  SELECT v.DatumPocetkaGarancije      -- NULL ako vozilo nema garanciju
    INTO :NEW.DatumPocetkaGarancije
    FROM RadniNalog rn
    JOIN Vozilo v ON v.BrojSasije = rn.BrojSasije
   WHERE rn.BrojNaloga = :NEW.BrojNaloga;
EXCEPTION
  WHEN NO_DATA_FOUND THEN
    RAISE_APPLICATION_ERROR(-20003,
      'Radni nalog ' || :NEW.BrojNaloga || ' ne postoji.');
END;
/

-- T16  GarancijskiZahtev | Update DatumPocetkaGarancije | DA – zabrana
CREATE OR REPLACE TRIGGER trg_gz_bu_zabrana
BEFORE UPDATE OF DatumPocetkaGarancije ON GarancijskiZahtev
FOR EACH ROW
BEGIN
  IF NOT pkg_denorm.g_kaskada THEN
    RAISE_APPLICATION_ERROR(-20002,
      'GarancijskiZahtev.DatumPocetkaGarancije se ne menja direktno (menja se preko Vozilo).');
  END IF;
END;
/

-- T17  RadniNalog | Update BrojSasije | DA – datum garancije novog vozila u zahteve naloga
CREATE OR REPLACE TRIGGER trg_rn_au_sasija
AFTER UPDATE OF BrojSasije ON RadniNalog
FOR EACH ROW
BEGIN
  pkg_denorm.g_kaskada := TRUE;

  UPDATE GarancijskiZahtev
     SET DatumPocetkaGarancije = (SELECT DatumPocetkaGarancije
                                    FROM Vozilo
                                   WHERE BrojSasije = :NEW.BrojSasije)
   WHERE BrojNaloga = :NEW.BrojNaloga;

  pkg_denorm.g_kaskada := FALSE;
EXCEPTION
  WHEN OTHERS THEN
    pkg_denorm.g_kaskada := FALSE;
    RAISE;
END;
/

-- T18  Vozilo | Update DatumPocetkaGarancije | DA – kaskada kroz RadniNalog
CREATE OR REPLACE TRIGGER trg_voz_au_garancija
AFTER UPDATE OF DatumPocetkaGarancije ON Vozilo
FOR EACH ROW
BEGIN
  pkg_denorm.g_kaskada := TRUE;

  UPDATE GarancijskiZahtev
     SET DatumPocetkaGarancije = :NEW.DatumPocetkaGarancije
   WHERE BrojNaloga IN (SELECT BrojNaloga
                          FROM RadniNalog
                         WHERE BrojSasije = :NEW.BrojSasije);

  pkg_denorm.g_kaskada := FALSE;
EXCEPTION
  WHEN OTHERS THEN
    pkg_denorm.g_kaskada := FALSE;
    RAISE;
END;
/


-- =====================================================================
-- G2: AvansniRacun – SifraKomitenta (short-circuit key, 3NF)
--     prečica: AvansniRacun -> RadniNalog -> Komitent
-- =====================================================================

-- T19  AvansniRacun | Insert i Update BrojNaloga | DA
CREATE OR REPLACE TRIGGER trg_ar_biu
BEFORE INSERT OR UPDATE OF BrojNaloga ON AvansniRacun
FOR EACH ROW
BEGIN
  SELECT SifraKomitenta
    INTO :NEW.SifraKomitenta
    FROM RadniNalog
   WHERE BrojNaloga = :NEW.BrojNaloga;
EXCEPTION
  WHEN NO_DATA_FOUND THEN
    RAISE_APPLICATION_ERROR(-20003,
      'Radni nalog ' || :NEW.BrojNaloga || ' ne postoji.');
END;
/

-- T20  AvansniRacun | Update SifraKomitenta | DA – zabrana
CREATE OR REPLACE TRIGGER trg_ar_bu_zabrana
BEFORE UPDATE OF SifraKomitenta ON AvansniRacun
FOR EACH ROW
BEGIN
  IF NOT pkg_denorm.g_kaskada THEN
    RAISE_APPLICATION_ERROR(-20002,
      'AvansniRacun.SifraKomitenta se ne menja direktno (menja se preko RadniNalog).');
  END IF;
END;
/

-- T21  RadniNalog | Update SifraKomitenta | DA – kaskada u AvansniRacun
CREATE OR REPLACE TRIGGER trg_rn_au_komitent
AFTER UPDATE OF SifraKomitenta ON RadniNalog
FOR EACH ROW
BEGIN
  pkg_denorm.g_kaskada := TRUE;

  UPDATE AvansniRacun
     SET SifraKomitenta = :NEW.SifraKomitenta
   WHERE BrojNaloga = :NEW.BrojNaloga;

  pkg_denorm.g_kaskada := FALSE;
EXCEPTION
  WHEN OTHERS THEN
    pkg_denorm.g_kaskada := FALSE;
    RAISE;
END;
/


-- ---------------------------------------------------------------------
-- Provera: svi trigeri moraju biti ENABLED i bez grešaka pri kompajliranju
-- ---------------------------------------------------------------------
SELECT trigger_name, table_name, triggering_event, status
  FROM user_triggers
 ORDER BY table_name, trigger_name;

SELECT name, type, line, text
  FROM user_errors
 WHERE type IN ('TRIGGER', 'PACKAGE');   -- očekivano: nijedan red
