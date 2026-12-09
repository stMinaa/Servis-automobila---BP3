# Servis automobila (BP3) – tehnički summary baze za izradu aplikacije

**SUBP:** Oracle AI Database 26ai Free (23.26), šema `SERVIS`.
**Imena u bazi su bez dijakritika** (`BrojPredracuna`, `SifraRU`, `Racun`, `StavkaRacuna`...).
**Test podaci:** mali ručni skup (nalozi 1001–1004, računi 5001–5002, avans 7001, zapisnik 1) + generisani: 50.000 naloga, 10.000 vozila (`BrojSasije LIKE 'TEST%'`), 50.000 računa, 20.000 zapisnika.

> ⚠ = ime nije zapisano u beleškama projekta, proveriti u bazi upitima iz poglavlja 6.
> Detalji po fazama: `deo2-denormalizacija.md`, `deo3-optimizacija.md`, `deo4-unapredjenje.md` (tamo su i tačna imena za deo 4).

---

## 1–2. Objekti u bazi (šta je napravljeno i šta radi)

### 1.1 Denormalizacija (deo 2)

**Dodate redundantne kolone**

| Tabela.kolona | Izvor | Šta radi |
|---|---|---|
| `DeoNaloga.BrojPredracuna` (A2) | `RadniNalog.BrojPredracuna` | Omogućava složeni FK `(BrojPredracuna, RedniBrojStavkePredracuna)` → `StavkaPredracuna`. |
| `OperacijaNaloga.BrojPredracuna` (A1) | `RadniNalog.BrojPredracuna` | Isto kao A2, za operacije. |
| `StavkaRacuna.BrojNaloga` (A6) | `Racun.BrojNaloga` | Omogućava FK-ove ka `OperacijaNaloga` i `DeoNaloga`. |
| `PrimljenaOprema.NazivOpreme` (B2) | `Oprema.Naziv` | Naziv opreme na zapisniku bez spajanja sa šifarnikom. |
| `KonstatovanoStanje.NazivStanja` (B1) | `VrstaStanja.Naziv` | Naziv stanja na zapisniku bez spajanja sa šifarnikom. |
| `GarancijskiZahtev.DatumPocetkaGarancije` (F1) | `Vozilo` preko `RadniNalog` (2 nivoa) | Datum garancije direktno na zahtevu. |
| `AvansniRacun.SifraKomitenta` (G2) | `RadniNalog.SifraKomitenta` | Prečica (short-circuit) od avansa direktno ka kupcu. |

**Dodata ograničenja**

| Ime | Šta radi |
|---|---|
| `chk_deo_predracun`, `chk_op_predracun` | `RedniBrojStavkePredracuna` sme biti popunjen samo ako je `BrojPredracuna` popunjen. Složeni FK se ne proverava kada je jedna kolona NULL. |
| `fk_sr_operacija` | `(BrojNaloga, RedniBrojOperacije)` u `StavkaRacuna` → `OperacijaNaloga`. |
| `fk_sr_deo` | `(BrojNaloga, RedniBrojDela)` u `StavkaRacuna` → `DeoNaloga`. |
| `fk_ar_komitent` | `AvansniRacun.SifraKomitenta` → `Komitent`. |
| ⚠ složeni FK u `DeoNaloga` i `OperacijaNaloga` | `(BrojPredracuna, RedniBrojStavkePredracuna)` → `StavkaPredracuna`. |

**Paket**

| Ime | Šta radi |
|---|---|
| `pkg_denorm` | Globalna zastavica `g_kaskada BOOLEAN`. Kaskadni triger je postavlja na TRUE, pa triger zabrane propušta njegovu izmenu kopije. |

**Trigeri (21)**

Obrazac je za svaku denormalizaciju isti. *BI* popunjava kopiju pri unosu. *BU zabrana* odbija ručnu izmenu kopije ili dela PK. *AU* kaskadno prenosi izmenu izvora na kopiju.

| # | Triger | Tabela / događaj | Šta radi |
|---|---|---|---|
| T01 | `trg_dn_bi` | DeoNaloga BEFORE INSERT | Upisuje `BrojPredracuna` iz naloga (NULL ako ga nalog nema). |
| T02 | `trg_dn_bu_zabrana` | DeoNaloga BEFORE UPDATE OF BrojNaloga, BrojPredracuna | Zabranjuje izmenu dela PK (-20001) i kopije (-20002). |
| T03 | `trg_on_bi` | OperacijaNaloga BEFORE INSERT | Isto kao T01. |
| T04 | `trg_on_bu_zabrana` | OperacijaNaloga BEFORE UPDATE OF BrojNaloga, BrojPredracuna | Isto kao T02. |
| T05 | `trg_rn_au_predracun` | RadniNalog AFTER UPDATE OF BrojPredracuna | Kaskada u DeoNaloga i OperacijaNaloga. |
| T06 | `trg_sr_bi` | StavkaRacuna BEFORE INSERT | Upisuje `BrojNaloga` iz računa. |
| T07 | `trg_sr_bu_zabrana` | StavkaRacuna BEFORE UPDATE OF BrojRacuna, BrojNaloga | Zabrana (-20001 / -20002). |
| T08 | `trg_rac_au_nalog` | Racun AFTER UPDATE OF BrojNaloga | Kaskada u StavkaRacuna. FK odbija ako stavke ne postoje na novom nalogu. |
| T09 | `trg_po_bi` | PrimljenaOprema BEFORE INSERT | Upisuje `NazivOpreme` iz šifarnika. |
| T10 | `trg_po_bu_zabrana` | PrimljenaOprema BEFORE UPDATE OF SifraOpreme, NazivOpreme | Zabrana. |
| T11 | `trg_opr_au_naziv` | Oprema AFTER UPDATE OF Naziv | Kaskada u PrimljenaOprema. |
| T12 | `trg_ks_bi` | KonstatovanoStanje BEFORE INSERT | Upisuje `NazivStanja`. |
| T13 | `trg_ks_bu_zabrana` | KonstatovanoStanje BEFORE UPDATE OF SifraStanja, NazivStanja | Zabrana. |
| T14 | `trg_vs_au_naziv` | VrstaStanja AFTER UPDATE OF Naziv | Kaskada u KonstatovanoStanje. |
| T15 | `trg_gz_biu` | GarancijskiZahtev BEFORE INSERT OR UPDATE OF BrojNaloga | Prolazi RadniNalog → Vozilo i upisuje datum. |
| T16 | `trg_gz_bu_zabrana` | GarancijskiZahtev BEFORE UPDATE OF DatumPocetkaGarancije | Zabrana (-20002). |
| T17 | `trg_rn_au_sasija` | RadniNalog AFTER UPDATE OF BrojSasije | Upisuje datum garancije novog vozila u zahteve naloga. |
| T18 | `trg_voz_au_garancija` | Vozilo AFTER UPDATE OF DatumPocetkaGarancije | Kaskada u sve zahteve čiji su nalozi za to vozilo. |
| T19 | `trg_ar_biu` | AvansniRacun BEFORE INSERT OR UPDATE OF BrojNaloga | Upisuje `SifraKomitenta` iz naloga. |
| T20 | `trg_ar_bu_zabrana` | AvansniRacun BEFORE UPDATE OF SifraKomitenta | Zabrana (-20002). |
| T21 | `trg_rn_au_komitent` | RadniNalog AFTER UPDATE OF SifraKomitenta | Kaskada u AvansniRacun. |

### 1.2 Optimizacija (deo 3)

| Objekat | Vrsta | Šta radi |
|---|---|---|
| `ix_rn_sasija` | B*-stablo, `RadniNalog(BrojSasije)` | Brza istorija popravki jednog vozila. |
| `ix_rn_datum` | B*-stablo, `RadniNalog(DatumKreiranja)` | Nalozi u opsegu datuma. |
| `ix_rac_kom_datum` | Kompozitni, `Racun(SifraKomitenta, DatumIzdavanja)` | Računi jednog komitenta u periodu. |
| `Racun` – particije | RANGE INTERVAL po godini `DatumIzdavanja` | Prva particija je `p2020`, ostale Oracle pravi sam (`SYS_P…`). Upit za jednu godinu čita samo jednu particiju. |
| `ZapisnikNapomene` | Nova tabela (vertikalna podela) | Duge kolone `PosebnaZapazanja`, `DopunskeNapomene`. PK = FK → `Zapisnik` `ON DELETE CASCADE`. |
| `Zapisnik` | Izmenjena | Bez napomena. Posle `MOVE` je urađen `ALTER INDEX PK_ZAPISNIK REBUILD`. |
| `ZapisnikPun` | Pogled (LEFT JOIN Zapisnik + ZapisnikNapomene) | Ceo zapisnik kao jedna tabela. |
| `trg_zapisnikpun_ins` | INSTEAD OF INSERT na `ZapisnikPun` | Unos kroz pogled raspoređuje podatke u dve tabele. |
| `Trebovanje.RadnaJedinica` | Nova kolona `VARCHAR2(50)` (Hard-Coded Values) | Zamenjuje `SifraRJ` i tabelu `RadnaJedinica`. |
| `chk_treb_rj` | CHECK | Dozvoljeno: `'0311 - RJ Servis Peugeot'`, `'0312 - RJ Servis Opel'`, `'0313 - RJ Servis Honda'`, `'0314 - RJ Vulkanizerska radionica'`. |
| `p_izmeni_sifre_rj(p_vrednosti VARCHAR2)` | Procedura | Menja skup dozvoljenih vrednosti. Vrednosti se odvajaju sa `;`, procedura pravi novi CHECK, briše stari i preimenuje novi u `chk_treb_rj`. |
| `Racun.UkupnaOsnovica`, `UkupanPDV`, `UkupanIznos` | Nove kolone `NUMBER(12,2) DEFAULT 0 NOT NULL` (Storing Derivable Values) | Zbirovi stavki računa. |
| `trg_sr_iznosi` | COMPOUND triger na `StavkaRacuna` (INSERT, UPDATE OF Kolicina/Cena/RabatProcenat/StopaPDV, DELETE) | AFTER EACH ROW pamti račune, AFTER STATEMENT preračunava zbirove (koristi `pkg_denorm.g_kaskada`). |
| `trg_rac_bu_iznosi_zabrana` | BEFORE UPDATE OF sume ON Racun | Zabranjuje ručnu izmenu zbirova (-20012). |

**Uklonjeno:** tabela `RadnaJedinica`, kolona `Trebovanje.SifraRJ`, FK `fk_treb_rj`.

### 1.3 Unapređenje baze (deo 4)

Tačna imena su u `deo4-unapredjenje.md`.

| Objekat | Šta radi |
|---|---|
| `Vozilo.TehnickiPodaci` (JSON) | 4a: dokumentni model, dodatni tehnički podaci vozila. |
| `CHK_VOZ_TEHNICKI_PODACI` (IS JSON VALIDATE + šema) | Odbija dokument koji ne odgovara šemi. |
| hibridni upit | Relacione kolone `Vozilo`/`RadniNalog`/`Komitent` + vrednosti iz JSON-a u istom SQL-u. |
| `RadniNalog.Embedding` VECTOR(384, FLOAT32) | 4b: embedding kolone `OpisNeispravnosti`. |
| `RN_EMBEDDING_IDX` (HNSW) | Približna (ANN) pretraga sličnih kvarova. |
| `TRG_RN_BU_OPIS_EMBEDDING` | Postavlja Embedding na NULL kad se opis promeni. |
| Python skripta (sentence-transformers) | Pravi embeddinge van baze i upisuje ih u VECTOR kolonu. |

JSON indeks nije napravljen. Duality View nije rađen.

---

## 3. Test scenariji

Svaka `RAISE_APPLICATION_ERROR` greška iz trigera dolazi sa pratećim linijama `ORA-06512: at "SERVIS.<TRIGER>", line n` i `ORA-04088: error during execution of trigger 'SERVIS.<TRIGER>'`. Posle svakog scenarija ide `ROLLBACK`.

### 3.1 Denormalizacija

| Objekat | ✅ Ispravan | ❌ Neispravan |
|---|---|---|
| T01 `trg_dn_bi` | `INSERT INTO DeoNaloga (BrojNaloga, RedniBroj, Kolicina, Cena, Ugradjen, SifraRobe, RedniBrojStavkePredracuna) VALUES (1002,1,1,6500,'N',103,2);` → `BrojPredracuna = 2`. Za nalog 1004: `(1004,1,1,1200,'D',101)` bez stavke predračuna → `BrojPredracuna = NULL`. | Isti INSERT sa `BrojNaloga = 9999` → `ORA-20003: Radni nalog 9999 ne postoji.` |
| T02 `trg_dn_bu_zabrana` | Kaskada iz T05 menja kopiju bez greške. | `UPDATE DeoNaloga SET BrojPredracuna = 1 WHERE BrojNaloga = 1002;` → `ORA-20002: DeoNaloga.BrojPredracuna se ne menja direktno (menja se preko RadniNalog).`<br>`UPDATE DeoNaloga SET BrojNaloga = 1003 WHERE BrojNaloga = 1002;` → `ORA-20001: DeoNaloga.BrojNaloga je deo primarnog ključa i ne može se menjati.` |
| T03 `trg_on_bi` | `INSERT INTO OperacijaNaloga (BrojNaloga, RedniBroj, CenaRadnogSata, Izvrsena, SifraUsluge, SifraRadnika) VALUES (1001,2,3000,'N',203,2);` → `BrojPredracuna = 1` | `BrojNaloga = 9999` → `ORA-20003` |
| T04 `trg_on_bu_zabrana` | (kao T02) | `UPDATE OperacijaNaloga SET BrojPredracuna = 2 WHERE BrojNaloga = 1001;` → `ORA-20002`<br>`UPDATE OperacijaNaloga SET BrojNaloga = 1002 WHERE BrojNaloga = 1004;` → `ORA-20001` |
| T05 `trg_rn_au_predracun` | `UPDATE RadniNalog SET BrojPredracuna = 2 WHERE BrojNaloga = 1003;` → u DeoNaloga i OperacijaNaloga naloga 1003 piše 2. | `UPDATE RadniNalog SET BrojPredracuna = NULL WHERE BrojNaloga = 1001;` → `ORA-02290: check constraint (SERVIS.CHK_DEO_PREDRACUN) violated` (kroz TRG_RN_AU_PREDRACUN). Odmah posle toga T02 i dalje vraća -20002, što pokazuje da je zastavica spuštena. |
| T06 `trg_sr_bi` | `INSERT INTO StavkaRacuna (BrojRacuna, RedniBroj, Kolicina, Cena, SifraRU, RedniBrojOperacije) VALUES (5001,4,0.5,3000,201,1);` → `BrojNaloga = 1001` | `BrojRacuna = 9999` → `ORA-20003: Račun 9999 ne postoji.` |
| `fk_sr_deo` | (stavka iz T06) | `INSERT INTO StavkaRacuna (BrojRacuna, RedniBroj, Kolicina, Cena, SifraRU, RedniBrojDela) VALUES (5001,5,1,500,103,9);` → `ORA-02291: integrity constraint (SERVIS.FK_SR_DEO) violated - parent key not found` |
| T07 `trg_sr_bu_zabrana` | (kaskada T08) | `UPDATE StavkaRacuna SET BrojNaloga = 1003 WHERE BrojRacuna = 5001;` → `ORA-20002` |
| T08 `trg_rac_au_nalog` | `UPDATE Racun SET BrojNaloga = 1001 WHERE BrojRacuna = 5002;` → obe stavke računa 5002 dobijaju 1001. | `UPDATE Racun SET BrojNaloga = 1003 WHERE BrojRacuna = 5001;` → `ORA-02291 … (SERVIS.FK_SR_DEO)` (nalog 1003 nema deo 2). |
| T09 `trg_po_bi` | `INSERT INTO PrimljenaOprema (BrojZapisnika, SifraOpreme, Kolicina) VALUES (1,4,1);` → `NazivOpreme = 'Sajla za vuču'` | `SifraOpreme = 99` → `ORA-20003: Oprema sa šifrom 99 ne postoji.` |
| T10 `trg_po_bu_zabrana` | (kaskada T11) | `UPDATE PrimljenaOprema SET NazivOpreme = 'X' WHERE SifraOpreme = 1;` → `ORA-20002`<br>`UPDATE PrimljenaOprema SET SifraOpreme = 4 WHERE SifraOpreme = 2;` → `ORA-20001` |
| T11 `trg_opr_au_naziv` | `UPDATE Oprema SET Naziv = 'Rezervni točak (pun)' WHERE SifraOpreme = 1;` → kopije su iste kao izvor. | `DELETE FROM Oprema WHERE SifraOpreme = 1;` → `ORA-02292: integrity constraint (SERVIS.⚠) violated - child record found` (RESTRICT, bez trigera). |
| T12 `trg_ks_bi` | `INSERT INTO VrstaStanja VALUES (4,'Stanje guma'); INSERT INTO KonstatovanoStanje (BrojZapisnika, SifraStanja, Vrednost) VALUES (1,4,'Zimske, 5 mm');` → `NazivStanja = 'Stanje guma'` | `SifraStanja = 99` → `ORA-20003: Vrsta stanja sa šifrom 99 ne postoji.` |
| T13 `trg_ks_bu_zabrana` | (kaskada T14) | `UPDATE KonstatovanoStanje SET NazivStanja = 'X' WHERE SifraStanja = 1;` → `ORA-20002` |
| T14 `trg_vs_au_naziv` | `UPDATE VrstaStanja SET Naziv = 'Pređena kilometraža' WHERE SifraStanja = 2;` → kopije su iste kao izvor. | `DELETE FROM VrstaStanja WHERE SifraStanja = 1;` → `ORA-02292` |
| T15 `trg_gz_biu` | `INSERT INTO GarancijskiZahtev (BrojZahteva, DatumIzdavanja, KvarKomentar, BrojNaloga) VALUES (3, DATE '2026-10-05', 'Demo', 1001);` → `15.03.2024`. Zatim `UPDATE … SET BrojNaloga = 1003 WHERE BrojZahteva = 3;` → `NULL` (Punto nema garanciju). | `BrojNaloga = 9999` → `ORA-20003` |
| T16 `trg_gz_bu_zabrana` | (kaskade T17/T18) | `UPDATE GarancijskiZahtev SET DatumPocetkaGarancije = DATE '2020-01-01' WHERE BrojZahteva = 1;` → `ORA-20002` |
| T17 `trg_rn_au_sasija` | `UPDATE RadniNalog SET BrojSasije = 'VF1RFB00X12345678' WHERE BrojNaloga = 1004;` → zahtev naloga 1004 dobija `01.06.2025` (Clio). | `UPDATE RadniNalog SET BrojSasije = 'NEPOSTOJI' WHERE BrojNaloga = 1004;` → `ORA-02291` (FK nalog → vozilo ⚠). |
| T18 `trg_voz_au_garancija` | `UPDATE Vozilo SET DatumPocetkaGarancije = DATE '2025-07-01' WHERE BrojSasije = 'VF1RFB00X12345678';` → svi zahtevi za Clio imaju `01.07.2025`. | `DELETE FROM Vozilo WHERE BrojSasije = 'VF1RFB00X12345678';` → `ORA-02292` |
| T19 `trg_ar_biu` | `INSERT INTO AvansniRacun (BrojAvansnogRacuna, DatumIzdavanja, SifraMesta, BrojNaloga) VALUES (7002, DATE '2026-10-05', 1, 1001);` → `SifraKomitenta = 1`. Zatim `UPDATE … SET BrojNaloga = 1003 WHERE BrojAvansnogRacuna = 7002;` → `2`. | `BrojNaloga = 9999` → `ORA-20003` |
| T20 `trg_ar_bu_zabrana` | (kaskada T21) | `UPDATE AvansniRacun SET SifraKomitenta = 3 WHERE BrojAvansnogRacuna = 7001;` → `ORA-20002` |
| T21 `trg_rn_au_komitent` | `UPDATE RadniNalog SET SifraKomitenta = 1 WHERE BrojNaloga = 1002;` → avans 7001 dobija `SifraKomitenta = 1`. | `UPDATE RadniNalog SET SifraKomitenta = 999 WHERE BrojNaloga = 1002;` → `ORA-02291` (FK nalog → komitent ⚠). |
| `pkg_denorm` | Svaka kaskada (T05, T08, T11…) prolazi kroz zabranu. | Posle neuspele kaskade (T05 ❌) ručna izmena kopije i dalje vraća `ORA-20002`. |
| Kontrola | Upit konzistentnosti (DEO 9 u `sql/Demo odbrana - trigeri.sql`) → 0 neslaganja za svih 7 kopija. | – |

### 3.2 Optimizacija

| Objekat | ✅ Ispravan | ❌ Neispravan |
|---|---|---|
| `ix_rn_sasija` | `EXPLAIN PLAN FOR SELECT * FROM RadniNalog WHERE BrojSasije = :sasija;` → `INDEX RANGE SCAN IX_RN_SASIJA`, cost 172 → 6. | `WHERE UPPER(BrojSasije) = :sasija` ili `LIKE '%123'` → `TABLE ACCESS FULL` (indeks se ne koristi). |
| `ix_rn_datum` | `WHERE DatumKreiranja >= DATE '2025-03-01' AND DatumKreiranja < DATE '2025-04-01'` → `INDEX RANGE SCAN IX_RN_DATUM`, cost 171 → 31. | `WHERE TRUNC(DatumKreiranja) = DATE '2025-03-15'` → `TABLE ACCESS FULL`, cost 174. Indeks nad funkcijom (FBI) nije napravljen. |
| `ix_rac_kom_datum` | `WHERE SifraKomitenta = :k AND DatumIzdavanja BETWEEN :od AND :do` → `INDEX RANGE SCAN IX_RAC_KOM_DATUM`, cost 104 → 95. | Samo `WHERE DatumIzdavanja BETWEEN …`, bez vodeće kolone → nema RANGE SCAN-a po ovom indeksu (FULL ili SKIP SCAN, proveriti). |
| Particije `Racun` | `WHERE DatumIzdavanja >= DATE '2023-01-01' AND DatumIzdavanja < DATE '2024-01-01'` → `PARTITION RANGE SINGLE` (Pstart = Pstop = 4), cost 103 → 16. Unos računa za novu godinu automatski pravi novu `SYS_P…` particiju (videti `user_tab_partitions`). | `WHERE EXTRACT(YEAR FROM DatumIzdavanja) = 2023` → `PARTITION RANGE ALL` (bez odsecanja particija). |
| `ZapisnikPun` + `trg_zapisnikpun_ins` | `INSERT INTO ZapisnikPun (...)` sa napomenama → po jedan red u `Zapisnik` i `ZapisnikNapomene`. Upit nad `Zapisnik` bez napomena (mart 2022): FULL cost 684 → 71. | `INSERT INTO ZapisnikPun` sa `BrojNaloga = 9999` → `ORA-02291` (FK zapisnik → nalog ⚠). |
| `chk_treb_rj` | `INSERT INTO Trebovanje (…, RadnaJedinica) VALUES (…, '0311 - RJ Servis Peugeot');` → OK | `RadnaJedinica = 'RJ X'` → `ORA-02290: check constraint (SERVIS.CHK_TREB_RJ) violated` |
| `p_izmeni_sifre_rj` | `BEGIN p_izmeni_sifre_rj('0311 - RJ Servis Peugeot;0312 - RJ Servis Opel;0313 - RJ Servis Honda;0314 - RJ Vulkanizerska radionica;0315 - RJ Limarija'); END;` → novi CHECK, a unos `'0315 - RJ Limarija'` sada prolazi. | `p_izmeni_sifre_rj(NULL)` → `ORA-20010` (prazan skup).<br>Skup bez vrednosti koja je već upisana u Trebovanje (npr. samo `'0312 - RJ Servis Opel'`) → `ORA-20011` (postojeći podaci krše novi skup). Tačan tekst poruka je u `deo3-optimizacija.md`. |
| `trg_sr_iznosi` | INSERT, UPDATE ili DELETE stavke računa 5001 → `UkupnaOsnovica/UkupanPDV/UkupanIznos` se preračunaju. Polazno stanje: 8700 / 1740 / 10440. | – (greška u stavci, npr. `fk_sr_deo`, poništava i preračun) |
| `trg_rac_bu_iznosi_zabrana` | Preračun iz `trg_sr_iznosi` prolazi. | `UPDATE Racun SET UkupanIznos = 0 WHERE BrojRacuna = 5001;` → `ORA-20012` |

### 3.3 Unapređenje (deo 4)

Detaljni scenariji su u `deo4-unapredjenje.md`.

| Objekat | ✅ Ispravan | ❌ Neispravan |
|---|---|---|
| JSON kolona + šema | `UPDATE Vozilo SET TehnickiPodaci = '{…ispravan dokument…}' WHERE BrojSasije = …;` → OK | Dokument koji ne odgovara šemi (pogrešan tip ili nedostaje obavezno polje) → `ORA-40875: JSON schema validation error` (proveriti) |
| hibridni upit | Vraća relacione kolone + polja iz JSON-a (JSON_VALUE). | – |
| VECTOR kolona + indeks | `SELECT … FROM RadniNalog ORDER BY VECTOR_DISTANCE(Embedding, :q, COSINE) FETCH APPROX FIRST 5 ROWS ONLY;` → najsličniji opisi kvara. EXPLAIN pokazuje vektorski indeks. | Vektor pogrešne dimenzije → `ORA-51803` (proveriti tačan tekst). |

---

## 4. Šta aplikacija mora da omogući

> Napomena: tačka 2 je zamenjena pravilom iz CLAUDE.md – forme prikazuju sve kolone; prazno polje se izostavlja iz INSERT-a.

Po slajdovima *BP3_Implementacija_projekta_2026*: isključivo SQL (bez ORM-a), svaka poruka SUBP-a prikazana u originalu, bez dodatnih validacija.

1. **CRUD za sve tabele i pogled `ZapisnikPun`**, uključujući složene ključeve (WHERE po oba dela PK u izmeni i brisanju).
2. **Forme za unos BEZ denormalizovanih i izvedenih kolona** (`BrojPredracuna` u delu/operaciji, `BrojNaloga` u stavci računa, nazivi, datum garancije, `SifraKomitenta` u avansu, zbirovi računa). BEFORE triger ih **tiho prepisuje**, pa unos ručne vrednosti ne bi ništa pokazao.
3. **Forme za izmenu SA tim kolonama**, da bi se demonstrirala zabrana (-20001/-20002/-20012).
4. **Prikaz cele poruke greške**: ceo string, uključujući `ORA-06512`/`ORA-04088` linije.
5. **Kontrola transakcije**: autocommit isključen, dugmad COMMIT i ROLLBACK, da se demo može ponavljati kao u SQL skripti.
6. **Prikaz pre/posle** za kaskade: posle UPDATE-a izvora automatski prikazati kopije (npr. delove i operacije naloga, stavke računa, zahteve vozila).
7. **Poziv procedure sa parametrom**: `p_izmeni_sifre_rj` sa tekstualnim poljem (vrednosti odvojene `;`), zatim prikaz trenutnog CHECK-a iz `user_constraints.search_condition`.
8. **EXPLAIN PLAN**: unos ili izbor upita → `EXPLAIN PLAN FOR …` + `SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY)`. Unapred spremni parovi upita (✅/❌) za svaki indeks i particionisanje.
9. **Pregled particija**: `user_tab_partitions` za `RACUN` (ime, high_value, broj redova).
10. **Meni 4a**: hibridni upit (relaciono + JSON), plus unos i izmena JSON dokumenta vozila da se vidi provera šeme.
11. **Meni 4b**: unos teksta kvara → aplikacija pravi embedding **istim Python modelom** kojim su napravljeni embeddingi u bazi → `VECTOR_DISTANCE` upit. Aplikacija je u Pythonu (`python-oracledb`, thin mode; vektor se šalje kao `array.array('f', …)`). Nov ili izmenjen opis neispravnosti mora dobiti i nov embedding.
12. **Napomena za `ZapisnikPun`**: postoji samo INSTEAD OF **INSERT**. Izmena i brisanje idu preko baznih tabela `Zapisnik` i `ZapisnikNapomene`. Brisanje zapisnika kaskadno briše napomene, ali ga blokiraju `PrimljenaOprema` i `KonstatovanoStanje`.
13. **Encoding**: podaci sadrže č, ć, ž, š, đ, pa klijent treba da radi u UTF-8. Prikaz datuma u formatu `DD.MM.YYYY`.

---

## 5. Odstupanja i bitne odluke

**Relacioni model**
- Normalizovan model nema `BrojPredracuna` u DeoNaloga/OperacijaNaloga, nema `BrojNaloga` u stavkama i nema `BrojRacuna` u AvansniRacun (2NF/3NF). Denormalizacija (A1, A2, A6) svesno vraća deo toga da bi veze postale pravi FK.
- `DatumPocetkaGarancije` je premešten iz `RadniNalog` u `Vozilo` (3NF).

**Denormalizacija**
- 7 denormalizacija (A1 je ista tehnika kao A2), 21 triger.
- Odbačeni kandidati: A3–A5 (ista tehnika); C (datumi zaglavlja u stavkama); D1, G1 (G1 bi F1 sveo na 1 nivo); E1/E4 (nazivi na računu, jer bi kaskada menjala već izdate račune); E2.
- DELETE izvora nema trigere: FK u Oracle-u podrazumevano radi kao RESTRICT (`ORA-02292`). Izmena PK izvora se takođe ne kaskadira (Oracle nema ON UPDATE), FK je blokira.
- Izmena FK kolona izvora (npr. `RadniNalog.BrojSasije`) tretira se kao ispravka greške pri unosu, pa se **kaskadira**, a ne zabranjuje.
- G2 pretpostavka: kupac na avansnom računu je komitent koji je naručio popravku.
- CHECK `chk_deo_predracun`/`chk_op_predracun` je dodat jer Oracle ne proverava složeni FK kad je jedna kolona NULL. Posledica: predračun se ne može skinuti sa naloga dok ga stavke referenciraju.
- Zastavica `g_kaskada` se vraća na FALSE i u EXCEPTION bloku, da zabrana ne ostane isključena posle greške.

**Optimizacija**
- Indeksi su birani po smislu, ne da bi se pokrili svi tipovi. Izbačeni su veštački primeri (skip scan, bitmap). FBI nad `TRUNC(DatumKreiranja)` je samo obrazložen, nije napravljen.
- Imena automatskih particija (`SYS_P…`) nisu menjana.
- Hard-Coded Values je primenjen na `RadnaJedinica` (4 stabilne vrednosti), ne na `Magacin` (samo numeričke šifre). CHECK čuva tekst `"šifra - naziv"` kao na dokumentu trebovanja, da naziv ne nestane iz baze. Vrednosti 0312–0314 su izmišljene, samo je 0311 sa dokumenta.
- Vertikalna podela: u dokumentu nisu DDL koraci podele, objašnjavaju se usmeno.

**Deo 4**
- 4a: izabran JSON (dokumentni model), ne objektno-relacioni ni graf. JSON atributi vozila su **proširenje** i ne postoje na originalnim dokumentima. Duality View nije rađen (opciono). JSON indeks nije napravljen jer ne bi bio smislen.
- 4b: vektorska pretraga nad `RadniNalog.OpisNeispravnosti`. Prvobitni opisi su bili generisani placeholderi, pa su zamenjeni realnim opisima kvarova. Učitavanje ONNX modela u Oracle nije uspelo (`ORA-40216`), pa embeddinge pravi Python (sentence-transformers), kao u 5P. Oracle čuva VECTOR kolonu, indeks i pretragu.

**Dokumentacija**
- Testovi trigera i procedura nisu u Word dokumentu, demonstriraju se na odbrani (sada kroz aplikaciju).

**Kodovi grešaka projekta**

| Kod | Značenje |
|---|---|
| -20001 | izmena kolone koja je deo PK |
| -20002 | direktna izmena redundantne kolone |
| -20003 | izvorni red ne postoji |
| -20010 | `p_izmeni_sifre_rj`: prazan skup vrednosti |
| -20011 | `p_izmeni_sifre_rj`: postojeći podaci krše novi skup |
| -20012 | ručna izmena zbirova računa |

---

## 6. Upiti za proveru tačnih imena (pokrenuti pre izrade aplikacije)

```sql
-- svi objekti šeme
SELECT object_type, object_name, status
  FROM user_objects
 WHERE object_type IN ('TABLE','VIEW','TRIGGER','PROCEDURE','FUNCTION','PACKAGE','INDEX','TYPE')
 ORDER BY object_type, object_name;

-- kolone posebnih tipova (deo 4)
SELECT table_name, column_name, data_type
  FROM user_tab_columns
 WHERE data_type IN ('JSON', 'VECTOR');

-- ograničenja (imena FK-ova označenih sa ⚠ i tekst CHECK-ova)
SELECT table_name, constraint_name, constraint_type, search_condition, r_constraint_name
  FROM user_constraints
 WHERE constraint_name NOT LIKE 'SYS%' AND constraint_name NOT LIKE 'BIN$%'
 ORDER BY table_name, constraint_type;

-- indeksi (uključujući vektorski)
SELECT index_name, index_type, table_name
  FROM user_indexes
 WHERE index_name NOT LIKE 'SYS%'
 ORDER BY table_name;

-- particije računa
SELECT partition_name, high_value, num_rows
  FROM user_tab_partitions
 WHERE table_name = 'RACUN'
 ORDER BY partition_position;
```
