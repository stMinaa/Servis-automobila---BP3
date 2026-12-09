# Servis automobila (BP3): tehnički summary faze „Denormalizacija + Trigeri + Napredna pretraga“

Okruženje: Oracle AI Database 26ai Free (lokalno, Windows), PDB `FREEPDB1`, šema/korisnik `SERVIS`.
Nazivi objekata su bez dijakritika (Č/Ć → C, Š → S, Đ → Dj).

---

## 1. Objekti u bazi

### 1.1 Kolone koje je dodala denormalizacija

| # | Tabela.kolona | Izvor | Tehnika |
|---|---|---|---|
| A2 | `DeoNaloga.BrojPredracuna` | `RadniNalog.BrojPredracuna` | pre-join, 2NF |
| A1 | `OperacijaNaloga.BrojPredracuna` | `RadniNalog.BrojPredracuna` | pre-join, 2NF |
| A6 | `StavkaRacuna.BrojNaloga` | `Racun.BrojNaloga` | pre-join, 2NF |
| B1 | `KonstatovanoStanje.NazivStanja` | `VrstaStanja.Naziv` | pre-join, 2NF |
| B2 | `PrimljenaOprema.NazivOpreme` | `Oprema.Naziv` | pre-join, 2NF |
| F1 | `GarancijskiZahtev.DatumPocetkaGarancije` | `Vozilo` preko `RadniNalog` | pre-join kroz 2 nivoa, 3NF |
| G2 | `AvansniRacun.SifraKomitenta` (NOT NULL) | `RadniNalog.SifraKomitenta` | short-circuit key, 3NF |

### 1.2 Ograničenja koja je omogućila ili zahtevala denormalizacija

| Ime | Tabela | Šta radi |
|---|---|---|
| `fk_dn_stavkapred` | DeoNaloga | (BrojPredracuna, RedniBrojStavkePredracuna) → StavkaPredracuna |
| `fk_on_stavkapred` | OperacijaNaloga | isto, za operacije |
| `chk_deo_predracun` | DeoNaloga | stavka predračuna ne sme postojati bez BrojPredracuna |
| `chk_op_predracun` | OperacijaNaloga | isto, za operacije |
| `fk_sr_operacija` | StavkaRacuna | (BrojNaloga, RedniBrojOperacije) → OperacijaNaloga |
| `fk_sr_deo` | StavkaRacuna | (BrojNaloga, RedniBrojDela) → DeoNaloga |
| `fk_ar_komitent` | AvansniRacun | SifraKomitenta → Komitent (nova veza, prečica) |

### 1.3 Paket

| Ime | Šta radi |
|---|---|
| `pkg_denorm` (promenljiva `g_kaskada BOOLEAN := FALSE`) | Zastavica tokom sesije: kaskadni triger je podiže dok menja kopiju, a triger zabrane odbija izmenu samo kad je spuštena. |

### 1.4 Trigeri (21)

| # | Ime | Tabela / događaj | Šta radi |
|---|---|---|---|
| 1 | `trg_dn_bi` | DeoNaloga, BEFORE INSERT | Upisuje BrojPredracuna iz naloga (NULL ako nalog nema predračun). |
| 2 | `trg_dn_bu_zabrana` | DeoNaloga, BEFORE UPDATE OF BrojNaloga, BrojPredracuna | Zabranjuje izmenu dela PK i ručnu izmenu kopije. |
| 3 | `trg_on_bi` | OperacijaNaloga, BEFORE INSERT | Upisuje BrojPredracuna iz naloga. |
| 4 | `trg_on_bu_zabrana` | OperacijaNaloga, BEFORE UPDATE OF BrojNaloga, BrojPredracuna | Zabranjuje izmenu dela PK i ručnu izmenu kopije. |
| 5 | `trg_rn_au_predracun` | RadniNalog, AFTER UPDATE OF BrojPredracuna | Kaskadno upisuje novi BrojPredracuna u DeoNaloga i OperacijaNaloga. |
| 6 | `trg_sr_bi` | StavkaRacuna, BEFORE INSERT | Upisuje BrojNaloga iz računa. |
| 7 | `trg_sr_bu_zabrana` | StavkaRacuna, BEFORE UPDATE OF BrojRacuna, BrojNaloga | Zabranjuje izmenu dela PK i ručnu izmenu kopije. |
| 8 | `trg_rac_au_nalog` | Racun, AFTER UPDATE OF BrojNaloga | Kaskadno upisuje novi BrojNaloga u stavke računa. |
| 9 | `trg_ks_bi` | KonstatovanoStanje, BEFORE INSERT | Upisuje NazivStanja iz šifarnika. |
| 10 | `trg_ks_bu_zabrana` | KonstatovanoStanje, BEFORE UPDATE OF SifraStanja, NazivStanja | Zabranjuje izmenu dela PK i ručnu izmenu kopije. |
| 11 | `trg_vs_au_naziv` | VrstaStanja, AFTER UPDATE OF Naziv | Kaskadno upisuje novi naziv. |
| 12 | `trg_po_bi` | PrimljenaOprema, BEFORE INSERT | Upisuje NazivOpreme iz šifarnika. |
| 13 | `trg_po_bu_zabrana` | PrimljenaOprema, BEFORE UPDATE OF SifraOpreme, NazivOpreme | Zabranjuje izmenu dela PK i ručnu izmenu kopije. |
| 14 | `trg_opr_au_naziv` | Oprema, AFTER UPDATE OF Naziv | Kaskadno upisuje novi naziv. |
| 15 | `trg_gz_biu` | GarancijskiZahtev, BEFORE INSERT OR UPDATE OF BrojNaloga | Prolazi nalog → vozilo i upisuje DatumPocetkaGarancije. |
| 16 | `trg_gz_bu_zabrana` | GarancijskiZahtev, BEFORE UPDATE OF DatumPocetkaGarancije | Zabranjuje ručnu izmenu kopije. |
| 17 | `trg_rn_au_sasija` | RadniNalog, AFTER UPDATE OF BrojSasije | Upisuje datum garancije novog vozila u zahteve tog naloga. |
| 18 | `trg_voz_au_garancija` | Vozilo, AFTER UPDATE OF DatumPocetkaGarancije | Upisuje novi datum u sve zahteve čiji se nalozi odnose na vozilo. |
| 19 | `trg_ar_biu` | AvansniRacun, BEFORE INSERT OR UPDATE OF BrojNaloga | Upisuje SifraKomitenta (naručioca) iz naloga. |
| 20 | `trg_ar_bu_zabrana` | AvansniRacun, BEFORE UPDATE OF SifraKomitenta | Zabranjuje ručnu izmenu kopije. |
| 21 | `trg_rn_au_komitent` | RadniNalog, AFTER UPDATE OF SifraKomitenta | Kaskadno upisuje novog naručioca u avansne račune naloga. |

Kodovi grešaka: **-20001** izmena dela PK · **-20002** ručna izmena kopije · **-20003** izvorni red ne postoji.

### 1.5 Procedure, funkcije, pogledi, indeksi, particije, tipovi
U ovoj fazi **nema ih**. Napredna pretraga (3.1) su obični SELECT upiti, ne objekti u bazi.

---

## 2. Test scenariji
Podaci: početni (nalozi 1001–1004) + dodatni (1005–1007). Svaki scenario završiti sa `ROLLBACK`.
Poruke ORA-2000x su tačan tekst iz trigera. Ispod njih Oracle dodaje i `ORA-06512` i `ORA-04088`.

### A2 – DeoNaloga (trigeri 1, 2, 5)
- **T1 ✔** `INSERT INTO DeoNaloga (BrojNaloga, RedniBroj, Kolicina, Cena, Ugradjen, SifraRobe) VALUES (1007, 2, 1, 1200, 'D', 101);` → BrojPredracuna = NULL (1007 nema predračun); za nalog 1005 bio bi 3.
- **T1 ✘** isto sa `BrojNaloga = 9999` → `ORA-20003: Radni nalog 9999 ne postoji.`
- **T2 ✔** `UPDATE DeoNaloga SET Ugradjen = 'D' WHERE BrojNaloga = 1007 AND RedniBroj = 1;` → 1 row updated.
- **T2 ✘** `UPDATE DeoNaloga SET BrojPredracuna = 4 WHERE BrojNaloga = 1005;` → `ORA-20002: DeoNaloga.BrojPredracuna se ne menja direktno (menja se preko RadniNalog).`
- **T2 ✘** `UPDATE DeoNaloga SET BrojNaloga = 1006 WHERE BrojNaloga = 1007;` → `ORA-20001: DeoNaloga.BrojNaloga je deo primarnog ključa i ne može se menjati.`
- **T5 ✔** `INSERT INTO Predracun VALUES (5, DATE '2026-10-23', 'Gotovina', 'Naknadni', 1, 1, 'VNKKG3D3X0A123456');` pa `UPDATE RadniNalog SET BrojPredracuna = 5 WHERE BrojNaloga = 1007;` → svi delovi i operacije naloga 1007 dobijaju 5.
- **T5 ✘ (CHECK)** `UPDATE RadniNalog SET BrojPredracuna = NULL WHERE BrojNaloga = 1005;` → `ORA-02290: check constraint (SERVIS.CHK_DEO_PREDRACUN) violated`, izmena naloga poništena.
- **T5 ✘ (FK)** `UPDATE RadniNalog SET BrojPredracuna = 2 WHERE BrojNaloga = 1001;` → `ORA-02291: integrity constraint (SERVIS.FK_DN_STAVKAPRED) violated - parent key not found` (deo pokazuje na stavku 3, a predračun 2 ima 2 stavke).

### A1 – OperacijaNaloga (trigeri 3, 4)
- **T3 ✔** `INSERT INTO OperacijaNaloga (BrojNaloga, RedniBroj, CenaRadnogSata, Izvrsena, SifraUsluge, SifraRadnika) VALUES (1005, 2, 3000, 'N', 203, 4);` → BrojPredracuna = 3.
- **T3 ✘** isto sa `BrojNaloga = 9999` → `ORA-20003: Radni nalog 9999 ne postoji.`
- **T4 ✔** `UPDATE OperacijaNaloga SET Izvrsena = 'D' WHERE BrojNaloga = 1007 AND RedniBroj = 2;` → 1 row updated.
- **T4 ✘** `UPDATE OperacijaNaloga SET BrojPredracuna = 1 WHERE BrojNaloga = 1002;` → `ORA-20002: OperacijaNaloga.BrojPredracuna se ne menja direktno (menja se preko RadniNalog).`

### A6 – StavkaRacuna (trigeri 6, 7, 8)
- **T6 ✔** `INSERT INTO StavkaRacuna (BrojRacuna, RedniBroj, Kolicina, Cena, SifraRU, RedniBrojOperacije) VALUES (5003, 3, 0.5, 3000, 205, 1);` → BrojNaloga = 1005.
- **T6 ✘ (FK)** isto, ali `RedniBroj = 4, SifraRU = 102, RedniBrojDela = 2` umesto operacije → `ORA-02291: integrity constraint (SERVIS.FK_SR_DEO) violated - parent key not found`.
- **T6 ✘** `BrojRacuna = 9999` → `ORA-20003: Račun 9999 ne postoji.`
- **T7 ✔** `UPDATE StavkaRacuna SET Cena = 8500 WHERE BrojRacuna = 5003 AND RedniBroj = 1;` → 1 row updated.
- **T7 ✘** `UPDATE StavkaRacuna SET BrojNaloga = 1006 WHERE BrojRacuna = 5003;` → `ORA-20002: StavkaRacuna.BrojNaloga se ne menja direktno (menja se preko Racun).`
- **T7 ✘** `UPDATE StavkaRacuna SET BrojRacuna = 5004 WHERE BrojRacuna = 5003;` → `ORA-20001: StavkaRacuna.BrojRacuna je deo primarnog ključa i ne može se menjati.`
- **T8 ✔** `UPDATE Racun SET BrojNaloga = 1001 WHERE BrojRacuna = 5002;` → obe stavke računa 5002 dobijaju 1001.
- **T8 ✘** `UPDATE Racun SET BrojNaloga = 1005 WHERE BrojRacuna = 5004;` → `ORA-02291: integrity constraint (SERVIS.FK_SR_OPERACIJA) violated - parent key not found` (nalog 1005 nema operaciju 2).

### B1 – KonstatovanoStanje (trigeri 9, 10, 11)
- **T9 ✔** `INSERT INTO KonstatovanoStanje (BrojZapisnika, SifraStanja, Vrednost) VALUES (3, 1, '1/4 rezervoara');` → NazivStanja = 'Nivo goriva'.
- **T9 ✘** `SifraStanja = 99` → `ORA-20003: Vrsta stanja sa šifrom 99 ne postoji.`
- **T10 ✔** `UPDATE KonstatovanoStanje SET Vrednost = '3/4 rezervoara' WHERE BrojZapisnika = 2 AND SifraStanja = 1;` → 1 row updated.
- **T10 ✘** `UPDATE KonstatovanoStanje SET NazivStanja = 'Gorivo' WHERE SifraStanja = 1;` → `ORA-20002: KonstatovanoStanje.NazivStanja se ne menja direktno (menja se preko VrstaStanja).`
- **T10 ✘** `UPDATE KonstatovanoStanje SET SifraStanja = 4 WHERE BrojZapisnika = 1 AND SifraStanja = 3;` → `ORA-20001: KonstatovanoStanje.SifraStanja je deo primarnog ključa i ne može se menjati.`
- **T11 ✔** `UPDATE VrstaStanja SET Naziv = 'Pređena kilometraža' WHERE SifraStanja = 2;` → kopija promenjena u zapisnicima 1 i 3.
- **T11 ✘** nema odbijanja u samom trigeru; posle kaskade `UPDATE KonstatovanoStanje SET NazivStanja = 'Km' WHERE SifraStanja = 2;` → `ORA-20002` (zastavica spuštena).

### B2 – PrimljenaOprema (trigeri 12, 13, 14)
- **T12 ✔** `INSERT INTO PrimljenaOprema (BrojZapisnika, SifraOpreme, Kolicina) VALUES (1, 4, 1);` → NazivOpreme = 'Sajla za vuču'.
- **T12 ✘** `SifraOpreme = 99` → `ORA-20003: Oprema sa šifrom 99 ne postoji.`
- **T13 ✔** `UPDATE PrimljenaOprema SET Kolicina = 2 WHERE BrojZapisnika = 1 AND SifraOpreme = 1;` → 1 row updated.
- **T13 ✘** `UPDATE PrimljenaOprema SET NazivOpreme = 'X' WHERE SifraOpreme = 1;` → `ORA-20002: PrimljenaOprema.NazivOpreme se ne menja direktno (menja se preko Oprema).`
- **T14 ✔** `UPDATE Oprema SET Naziv = 'Rezervni točak (pun)' WHERE SifraOpreme = 1;` → kopija promenjena u zapisnicima 1 i 2.
- **T14 ✘** kao T11: posle kaskade ručna izmena kopije → `ORA-20002`.

### F1 – GarancijskiZahtev (trigeri 15–18)
- **T15 ✔** `INSERT INTO GarancijskiZahtev (BrojZahteva, DatumIzdavanja, KvarKomentar, BrojNaloga) VALUES (5, DATE '2026-11-10', 'Kvar senzora', 1001);` → 15.03.2024; za nalog 1005 (Ford) → NULL; `UPDATE ... SET BrojNaloga = 1006 WHERE BrojZahteva = 6;` → 20.02.2025.
- **T15 ✘** `BrojNaloga = 9999` → `ORA-20003: Radni nalog 9999 ne postoji.`
- **T16 ✔** izmena kroz kaskadu (T17/T18) prolazi.
- **T16 ✘** `UPDATE GarancijskiZahtev SET DatumPocetkaGarancije = DATE '2020-01-01' WHERE BrojZahteva = 1;` → `ORA-20002: GarancijskiZahtev.DatumPocetkaGarancije se ne menja direktno (menja se preko Vozilo).`
- **T17 ✔** `UPDATE RadniNalog SET BrojSasije = 'VF1RFB00X12345678' WHERE BrojNaloga = 1004;` → zahtev 2: 15.03.2024 → 01.06.2025.
- **T17 ✘** `BrojSasije = 'NEPOSTOJI'` → `ORA-02291: integrity constraint (SERVIS.FK_RN_VOZILO) violated - parent key not found` (FK, pre kaskade).
- **T18 ✔** `UPDATE Vozilo SET DatumPocetkaGarancije = DATE '2025-07-01' WHERE BrojSasije = 'VF1RFB00X12345678';` → svi zahtevi za Clio dobijaju 01.07.2025.
- **T18 ✘** nema odbijanja u trigeru; posle kaskade ručna izmena kopije → `ORA-20002`.

### G2 – AvansniRacun (trigeri 19, 20, 21)
- **T19 ✔** `INSERT INTO AvansniRacun (BrojAvansnogRacuna, DatumIzdavanja, SifraMesta, BrojNaloga) VALUES (7004, DATE '2026-11-10', 1, 1001);` → SifraKomitenta = 1 (kolona je NOT NULL, a nije navedena); `UPDATE ... SET BrojNaloga = 1003 WHERE BrojAvansnogRacuna = 7004;` → 2.
- **T19 ✘** `BrojNaloga = 9999` → `ORA-20003: Radni nalog 9999 ne postoji.`
- **T20 ✔** izmena kroz kaskadu (T21) prolazi.
- **T20 ✘** `UPDATE AvansniRacun SET SifraKomitenta = 3 WHERE BrojAvansnogRacuna = 7001;` → `ORA-20002: AvansniRacun.SifraKomitenta se ne menja direktno (menja se preko RadniNalog).`
- **T21 ✔** `UPDATE RadniNalog SET SifraKomitenta = 1 WHERE BrojNaloga = 1002;` → avans 7001: 4 → 1.
- **T21 ✘** `SifraKomitenta = 999` → `ORA-02291: integrity constraint (SERVIS.FK_RN_KOMITENT) violated - parent key not found`.

### pkg_denorm
- **✔** posle uspešne kaskade (npr. T5 ✔) ručna izmena kopije i dalje daje `ORA-20002`.
- **✘ (oporavak)** posle pukle kaskade (T5 ✘ CHECK) ručna izmena kopije i dalje daje `ORA-20002`, jer `EXCEPTION ... RAISE` spušta zastavicu.

### DELETE izvora (bez trigera, FK RESTRICT)
- `DELETE FROM RadniNalog WHERE BrojNaloga = 1005;` / `DELETE FROM Racun WHERE BrojRacuna = 5001;` / `DELETE FROM VrstaStanja WHERE SifraStanja = 1;` / `DELETE FROM Vozilo WHERE BrojSasije = 'WF0XXXGCDX1234567';` → `ORA-02292: integrity constraint (...) violated - child record found`.

### Zbirna provera konzistentnosti
Upit koji za svaku od 7 kopija broji redove različite od izvora (`DECODE(kopija, izvor, 0, 1) = 1`; ceo upit je u `sql/Demo odbrana - trigeri.sql`, DEO 9) → **0 u svih 7 redova**.

---

## 3. Šta aplikacija treba da omogući za demonstraciju

> Napomena: tačke 1 i 6 su zamenjene pravilima iz CLAUDE.md (sve kolone vidljive i izmenljive, bez padajućih lista koje ograničavaju unos).

1. **Forme za unos bez redundantnih kolona.** DeoNaloga, OperacijaNaloga, StavkaRacuna, KonstatovanoStanje, PrimljenaOprema, GarancijskiZahtev i AvansniRacun: kopija se prikazuje kao read-only polje koje se popunjava posle snimanja (ponovno čitanje reda posle INSERT-a).
2. **„Pokušaj ručne izmene“ kopije.** Dugme ili polje koje šalje UPDATE nad kopijom, da se pokaže ORA-20002 (i ORA-20001 za deo PK).
3. **Prikaz greške iz baze.** Hvatanje izuzetka i prikaz koda i poruke (ORA-20001/2/3, 02290, 02291, 02292).
4. **Izmena izvora sa prikazom pre/posle.** Promena predračuna, vozila ili naručioca na nalogu, naloga na računu, naziva u šifarniku i datuma garancije na vozilu, sa tabelom pogođenih redova pre i posle.
5. **Demo režim transakcije.** Izmene u jednoj transakciji, sa dugmićima Commit / Rollback, da se demo može ponavljati.
6. **Izbor stavke predračuna iz padajuće liste.** Filtrirano na stavke predračuna izabranog naloga (RedniBrojStavkePredracuna bira korisnik, BrojPredracuna triger). Isto za operaciju/deo pri unosu stavke računa: samo operacije i delovi naloga tog računa.
7. **Ekran „Konzistentnost“.** Pokreće zbirni upit (0 neslaganja) i `SELECT trigger_name, table_name, status FROM user_triggers`.
8. **Izveštaji napredne pretrage (3.1).** Pet upita kao read-only izveštaji: pregled naloga, vrednost računa, kupci > 10.000, predračun vs. realizacija (koristi A2), nalozi spremni za zaključenje. Nema parametara; po želji filter po nalogu ili kupcu.
9. **Jedna konekcija po korisniku/sesiji je dovoljna.** `g_kaskada` je per-session i trigeri je uvek vraćaju na FALSE.
10. EXPLAIN PLAN i pozivi procedura **nisu potrebni za ovu fazu** (to je faza optimizacije).

---

## 4. Odstupanja i bitne odluke

- **Oracle umesto PostgreSQL-a**, jer prezentacije 2V i 2P koriste Oracle.
- **7 denormalizacija** (A1 je duplikat A2). Odbačeni kandidati: A3–A5 (ista tehnika), C (datumi zaglavlja), D1, E1/E4 (kaskada bi menjala izdate račune), E2, G1 (ukrstio bi se sa F1).
- **Jedan kaskadni triger za A1 i A2** (`trg_rn_au_predracun`), jer je izvor isti.
- **Zabrana izmene PK i kopije je u jednom trigeru po tabeli**, a razlikuje se pomoću `UPDATING('kolona')`. Dva reda iz tabele specifikacije realizovana su jednim trigerom.
- **F1 i G2 ne zabranjuju promenu BrojNaloga** (nije deo PK). Kopija se ponovo računa, zato je triger `BEFORE INSERT OR UPDATE OF BrojNaloga`.
- **Nema trigera za DELETE niti za izmenu PK izvora.** Oracle nema ON UPDATE, a podrazumevani FK (NO ACTION) radi kao RESTRICT.
- **Zastavica u paketu** (`pkg_denorm.g_kaskada`), po obrascu iz 2P. Dodatno: `EXCEPTION WHEN OTHERS → g_kaskada := FALSE; RAISE;` u svakom kaskadnom trigeru (2P to nema).
- **Mutating table izbegnut.** Kaskade menjaju samo kopiju, pa se na odredištu okida samo triger zabrane, koji ne čita tabele.
- **Dodati CHECK `chk_deo_predracun` / `chk_op_predracun`.** Kompozitni FK se ne proverava kada je jedna kolona NULL. Posledica: nalogu se ne može ukloniti predračun dok delovi ili operacije pokazuju na njegove stavke.
- **`AvansniRacun.SifraKomitenta` je NOT NULL.** BEFORE triger je popunjava pre provere ograničenja.
- **Logičke kolone su `CHAR(1)` 'D'/'N' + CHECK**, a ne BOOLEAN (kompatibilnost sa starijim Oracle verzijama).
- **Poznato ograničenje A1/A2:** FK proverava samo postojanje stavke. Zamena predračuna drugim koji ima dovoljno stavki prolazi, iako stavka može značiti drugu robu.
- **3.2 nema samostalnih procedura**, samo trigere i paket (zadatak traži trigere iz faze denormalizacije).
- **3.1 Napredna pretraga nema zvanične specifikacije.** Urađeno 5 složenih SELECT upita. Za upit 4 su ručno promenjene količine/cene delova 1001/1, 1005/1 i 1006/1, da bi postojale razlike.
- **Promene iz kasnijih faza koje utiču na ovo:**
  - Racun je particionisan.
  - Racun ima kolone UkupnaOsnovica, UkupanPDV i UkupanIznos, koje održava COMPOUND triger `trg_sr_iznosi` nad StavkaRacuna (koristi isti `pkg_denorm.g_kaskada`), uz zabranu `trg_rac_bu_iznosi_zabrana` (-20012).
  - Zapisnik je podeljen na Zapisnik + ZapisnikNapomene (pogled ZapisnikPun).
  - Tabela RadnaJedinica je uklonjena (Trebovanje.RadnaJedinica + CHECK).
  - Upiti 2 i 3 iz 3.1 sada mogu da koriste `Racun.UkupanIznos` umesto SUM nad stavkama.
- **Testovi nisu u dokumentu**, demonstriraju se na odbrani. Skripte: `sql/Trigeri - denormalizacija (Oracle).sql`, `sql/Demo odbrana - trigeri.sql`.
