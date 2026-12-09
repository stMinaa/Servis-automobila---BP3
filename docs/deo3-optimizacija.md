# Servis automobila (BP3) – Faza 3: Optimizacija – tehnički summary za aplikaciju

SUBP: Oracle AI Database 26ai Free (23.26), šema **SERVIS**. Nazivi kolona u bazi su bez dijakritika (BrojRacuna, SifraKomitenta…).
Faza oslanja na objekte iz faze 2 (denormalizacija): paket **pkg_denorm** (promenljiva `g_kaskada`) i triger **trg_sr_bu_zabrana**.

---

## 1–2. Objekti u bazi i šta rade

### 1.1 Indeksi (svi nad postojećim tabelama)
| Objekat | Tip | Šta radi |
|---|---|---|
| `ix_rn_sasija` ON RadniNalog(BrojSasije) | B*-stablo | Ubrzava pronalaženje svih naloga jednog vozila (FK, istorija vozila; koristi ga i triger iz faze 2 nad Vozilo). |
| `ix_rn_datum` ON RadniNalog(DatumKreiranja) | B*-stablo | Ubrzava upite po datumu kreiranja naloga kada je uslov napisan kao opseg (`>= dan AND < dan+1`). |
| `ix_rac_kom_datum` ON Racun(SifraKomitenta, DatumIzdavanja) | kompozitni B* | Ubrzava pregled računa jednog komitenta za period (jednakost po komitentu + opseg po datumu). |

### 1.2 Horizontalno particionisanje
| Objekat | Šta radi |
|---|---|
| Tabela **Racun** – `PARTITION BY RANGE (DatumIzdavanja) INTERVAL (NUMTOYMINTERVAL(1,'YEAR'))`, početna particija **P2020** (`VALUES LESS THAN (DATE '2021-01-01')`) | Računi su podeljeni po godini izdavanja; upit za jednu godinu čita samo tu particiju (partition pruning); Oracle sam kreira particiju za svaku novu godinu. |
| Automatske particije **SYS_P755, SYS_P753, SYS_P754, SYS_P756, SYS_P757, SYS_P752** (godine 2021–2026, tim redom po granici) | Sistemska imena – **nisu preimenovana** (odluka). Imena su specifična za ovu instancu baze; pri ponovnom kreiranju biće drugačija. |

### 1.3 Vertikalno particionisanje
| Objekat | Šta radi |
|---|---|
| Tabela **ZapisnikNapomene** (BrojZapisnika NUMBER, PosebnaZapazanja VARCHAR2(500), DopunskeNapomene VARCHAR2(500)) | Izdvojene duge tekstualne napomene zapisnika (veza 1:1 sa Zapisnik). |
| `pk_zapisnik_napomene` PRIMARY KEY (BrojZapisnika) | Isti ključ kao Zapisnik. |
| `fk_zapnap_zapisnik` FOREIGN KEY (BrojZapisnika) REFERENCES Zapisnik ON DELETE CASCADE | Napomene ne postoje bez zapisnika; brisanje zapisnika briše i napomene. |
| Tabela **Zapisnik** – obrisane kolone `PosebnaZapazanja`, `DopunskeNapomene`; tabela sažeta (`MOVE`), indeks `PK_ZAPISNIK` ponovo izgrađen (`REBUILD`) | Osnovna tabela ima kraće redove → upiti nad osnovnim podacima čitaju manje blokova. |
| Pogled **ZapisnikPun** (Zapisnik LEFT JOIN ZapisnikNapomene) | Vraća zapisnik u originalnoj strukturi (sve kolone, uključujući napomene). |
| Triger **trg_zapisnikpun_ins** – INSTEAD OF INSERT ON ZapisnikPun | Unos kroz pogled raspoređuje u Zapisnik i (samo ako postoji bar jedna napomena) u ZapisnikNapomene. |
| **Bez INSTEAD OF UPDATE** nad ZapisnikPun | UPDATE kolona iz Zapisnik (key-preserved) radi direktno (Oracle dozvoljava). UPDATE kolona iz ZapisnikNapomene (outer-joined) → ORA-01763. |
| **Bez INSTEAD OF DELETE** nad ZapisnikPun | DELETE radi direktno (Zapisnik je key-preserved); CASCADE briše ZapisnikNapomene. Ako postoje deca u KonstatovanoStanje (FK_KS_ZAPISNIK) → ORA-02292. |

### 1.4 Logička optimizacija – Hard-Coded Values (RadnaJedinica)
| Objekat | Šta radi |
|---|---|
| **Obrisana tabela RadnaJedinica**, obrisan FK `fk_treb_rj`, obrisana kolona `Trebovanje.SifraRJ` | Šifarnik od 4 stabilne vrednosti zamenjen ograničenjem. |
| Kolona **Trebovanje.RadnaJedinica VARCHAR2(50)** (nullable) | Čuva „šifra - naziv“ radne jedinice, u obliku kao na dokumentu trebovanja. |
| `chk_treb_rj` CHECK (RadnaJedinica IN ('0311 - RJ Servis Peugeot','0312 - RJ Servis Opel','0313 - RJ Servis Honda','0314 - RJ Vulkanizerska radionica')) | Dozvoljava samo navedene radne jedinice (tačno poklapanje, osetljivo na velika/mala slova). |
| Procedura **p_izmeni_sifre_rj(p_vrednosti IN VARCHAR2)** | Menja dozvoljeni skup vrednosti: prima vrednosti odvojene `;`, dodaje novo ograničenje `chk_treb_rj_novo`, briše staro i preimenuje novo u `chk_treb_rj`. Ako postojeći podaci ne odgovaraju novoj listi – odbija izmenu (staro ostaje). |

### 1.5 Logička optimizacija – Storing Derivable Values (ukupni iznosi računa)
| Objekat | Šta radi |
|---|---|
| Kolone **Racun.UkupnaOsnovica, UkupanPDV, UkupanIznos** – NUMBER(12,2) DEFAULT 0 NOT NULL | Sačuvane sume stavki računa (nov račun bez stavki = 0). |
| Triger **trg_sr_iznosi** – COMPOUND, FOR INSERT OR UPDATE OF Kolicina, Cena, RabatProcenat, StopaPDV OR DELETE ON StavkaRacuna | Posle svake izmene stavki ponovo sabira sve stavke pogođenih računa i upisuje sume u Racun (compound zbog mutating table; postavlja `pkg_denorm.g_kaskada`). |
| Triger **trg_rac_bu_iznosi_zabrana** – BEFORE UPDATE OF UkupnaOsnovica, UkupanPDV, UkupanIznos ON Racun | Zabranjuje direktnu izmenu suma (dozvoljena samo iz trg_sr_iznosi). |

Formula (ista kao upit „Vrednost računa“ iz 3.1, sa NVL):
osnovica = Σ Kolicina·Cena·(1 − Rabat/100); PDV = Σ osnovica·StopaPDV/100; ukupno = Σ osnovica·(1 + StopaPDV/100); svaka suma ROUND(…, 2).

### 1.6 Ostalo
- **Tipovi (CREATE TYPE): nema.** U trigeru trg_sr_iznosi postoji samo lokalni PL/SQL tip kolekcije `t_racuni` (nije objekat šeme).
- **Funkcije i paketi: nisu dodati u ovoj fazi** (koristi se postojeći `pkg_denorm` iz faze 2).
- **Brojevi korisničkih grešaka u projektu:** -20001…-20003 (faza 2), **-20010, -20011** (procedura RJ), **-20012** (zabrana suma).

### 1.7 Test podaci (generisani za analizu planova)
| Tabela | Broj | Kako prepoznati |
|---|---|---|
| Vozilo | 10.000 | BrojSasije `'TEST' + 13 cifara` (npr. `TEST0000000000123`), RegistarskiBroj `NI#####TS` |
| RadniNalog | 50.000 | BrojSasije LIKE 'TEST%'; po 5 naloga po vozilu; DatumKreiranja 2020–2025 sa vremenom 07:00–16:59 |
| Racun | 50.000 | po jedan za svaki generisani nalog; DatumIzdavanja = dan kreiranja + 0–4 dana; 7 komitenata × ~7.140; bez stavki (sume = 0) |
| Zapisnik / ZapisnikNapomene | 20.000 | LiceKojeJeDovezloVozilo `'Generisano lice N'`; napomene ~400 znakova |
Originalni (ručni) podaci: računi 5001–5004 sa stavkama (5001: 8700 / 1740 / 10440), nalog 1001, 1 trebovanje (RadnaJedinica = '0311 - RJ Servis Peugeot').

---

## 3. Test scenariji (ispravan / neispravan)

Napomena: u Oracle 23ai poruke ponekad imaju dodatni opis na kraju; kod grešaka iz trigera/procedure ispod glavne poruke dolaze i `ORA-06512: at "SERVIS.<objekat>", line N` (i `ORA-04088` kod trigera).

### Indeksi (provera: `EXPLAIN PLAN FOR …; SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY);`)
| Objekat | Ispravan (indeks se koristi) | Neispravan (indeks se NE koristi) |
|---|---|---|
| ix_rn_sasija | `SELECT BrojNaloga, DatumKreiranja, OpisNeispravnosti FROM RadniNalog WHERE BrojSasije = 'TEST0000000000123'` → **INDEX RANGE SCAN IX_RN_SASIJA** (cost 6; bez indeksa FULL 172) | `… WHERE BrojSasije LIKE '%123'` → **TABLE ACCESS FULL** (vodeći džoker) |
| ix_rn_datum | `… WHERE DatumKreiranja >= DATE '2022-03-15' AND DatumKreiranja < DATE '2022-03-16'` → **INDEX RANGE SCAN IX_RN_DATUM** (cost 31; bez indeksa 171) | `… WHERE TRUNC(DatumKreiranja) = DATE '2022-03-15'` → **TABLE ACCESS FULL** (cost 174; funkcija nad kolonom) |
| ix_rac_kom_datum | `SELECT BrojRacuna, DatumIzdavanja, BrojNaloga FROM Racun WHERE SifraKomitenta = 3 AND DatumIzdavanja >= DATE '2022-03-01' AND DatumIzdavanja < DATE '2022-04-01'` → **INDEX RANGE SCAN IX_RAC_KOM_DATUM** | `… WHERE SifraKomitenta = 3` (bez datuma, 1/7 tabele) → očekivano **full scan** (indeks se ne isplati) – proveriti |
Dodatno: ispravnost upita po datumu – `WHERE DatumKreiranja = DATE '2022-03-15'` vraća **0** redova, TRUNC i opseg vraćaju **25**.
⚠ Plan za ix_rac_kom_datum (cost 104 → 95) snimljen je **pre** particionisanja Racun; posle particionisanja plan može imati i operacije PARTITION RANGE / TABLE ACCESS BY GLOBAL INDEX ROWID – ponovo proveriti u aplikaciji.

### Horizontalno particionisanje (Racun)
| | Naredba | Očekivano |
|---|---|---|
| Ispravan (pruning) | `EXPLAIN PLAN FOR SELECT BrojRacuna, DatumIzdavanja, SifraKomitenta, BrojNaloga FROM Racun WHERE DatumIzdavanja >= DATE '2023-01-01' AND DatumIzdavanja < DATE '2024-01-01'` | **PARTITION RANGE SINGLE**, Pstart = Pstop = 4, cost 16 (pre particionisanja FULL 103) |
| Neispravan (bez pruninga) | `EXPLAIN PLAN FOR SELECT BrojRacuna FROM Racun WHERE BrojNaloga = 1001` | **PARTITION RANGE ALL** – nema uslova po ključu particionisanja |
| Pregled particija | `SELECT partition_name, high_value, num_rows FROM user_tab_partitions WHERE table_name = 'RACUN' ORDER BY partition_position` | P2020…SYS_P752, ~9.100–9.150 redova po godini (2025: 4.375; 2026: 4) – posle `DBMS_STATS.GATHER_TABLE_STATS(USER,'RACUN')` |
| Automatska particija | `INSERT INTO Racun (BrojRacuna, DatumIzdavanja, BrojNaloga, SifraKomitenta) VALUES (999999, DATE '2027-03-01', 1001, 1)` | Nova SYS_P… particija za 2027. **ROLLBACK briše red, ali particija ostaje** (DDL). |
| Čitanje particije po datumu | `SELECT COUNT(*) FROM Racun PARTITION FOR (DATE '2023-06-01')` | 9.125 |

### Vertikalno particionisanje (ZapisnikPun / trg_zapisnikpun_ins)
| | Naredba | Očekivano |
|---|---|---|
| Ispravan unos kroz pogled | `INSERT INTO ZapisnikPun (BrojZapisnika, Datum, PosebnaZapazanja, DopunskeNapomene, RokPlacanja, LiceKojeJeDovezloVozilo, BrojNaloga) VALUES (<novi broj>, SYSDATE, 'Ogrebotina…', 'Akumulator…', SYSDATE+15, 'Petar Petrović', <nalog bez zapisnika>)` | `1 row inserted`; red u **Zapisnik** (bez napomena) + red u **ZapisnikNapomene** (isti ključ); `SELECT * FROM ZapisnikPun` vraća sve kolone |
| Unos bez napomena | isti INSERT sa NULL napomenama | red samo u Zapisnik; u ZapisnikNapomene nema reda; pogled vraća NULL napomene (LEFT JOIN) |
| Neispravan – postojeći ključ | isti INSERT sa postojećim BrojZapisnika | **ORA-00001: unique constraint (SERVIS.PK_ZAPISNIK) violated** + ORA-06512 / ORA-04088 (TRG_ZAPISNIKPUN_INS) |
| Neispravan – napomena bez zapisnika | `INSERT INTO ZapisnikNapomene VALUES (999999999, 'x', 'y')` | **ORA-02291: integrity constraint (SERVIS.FK_ZAPNAP_ZAPISNIK) violated - parent key not found** |
| CASCADE | `DELETE FROM Zapisnik WHERE BrojZapisnika = <broj>` | briše se i red iz ZapisnikNapomene |
| Plan | `EXPLAIN PLAN FOR SELECT BrojZapisnika, Datum, BrojNaloga, RokPlacanja FROM Zapisnik WHERE Datum >= DATE '2022-03-01' AND Datum < DATE '2022-04-01'` | TABLE ACCESS FULL, **cost 71** (pre podele 684 – samo screenshot, ne može se ponoviti) |

### Hard-Coded Values (chk_treb_rj, p_izmeni_sifre_rj)
| | Naredba | Očekivano |
|---|---|---|
| Ispravan unos/izmena | `UPDATE Trebovanje SET RadnaJedinica = '0312 - RJ Servis Opel' WHERE BrojTrebovanja = <broj>` | `1 row updated` |
| Neispravan – nedozvoljena RJ | `UPDATE Trebovanje SET RadnaJedinica = '0315 - RJ Limarija' WHERE BrojTrebovanja = <broj>` | **ORA-02290: check constraint (SERVIS.CHK_TREB_RJ) violated** |
| Neispravan – druga velika/mala slova | `… SET RadnaJedinica = '0311 - RJ SERVIS PEUGEOT'` | **ORA-02290** (tačno poklapanje) |
| Procedura – ispravan poziv | `BEGIN p_izmeni_sifre_rj('0311 - RJ Servis Peugeot;0312 - RJ Servis Opel;0313 - RJ Servis Honda;0314 - RJ Vulkanizerska radionica;0315 - RJ Limarija'); END;` | uspešno; `SELECT search_condition FROM user_constraints WHERE table_name='TREBOVANJE' AND constraint_name='CHK_TREB_RJ'` prikazuje 5 vrednosti; posle toga UPDATE na '0315 - RJ Limarija' prolazi |
| Procedura – prazan parametar | `BEGIN p_izmeni_sifre_rj(NULL); END;` | **ORA-20010: Potrebno je zadati bar jednu radnu jedinicu, npr. 0311 - RJ Servis Peugeot;0312 - RJ Servis Opel.** |
| Procedura – uklanjanje korišćene RJ | lista bez '0311 - RJ Servis Peugeot' dok je trebovanje koristi | **ORA-20011: Izmena odbijena: postoje trebovanja sa radnom jedinicom koja nije u novoj listi.** (staro ograničenje ostaje) |
| Vraćanje | `p_izmeni_sifre_rj` sa 4 originalne vrednosti | pravilo sa 4 vrednosti |
⚠ Procedura izvršava DDL → **implicitni COMMIT** pre izvršavanja: sve nepotvrđene izmene pre poziva postaju trajne; ROLLBACK posle poziva ih ne poništava.

### Storing Derivable Values (trg_sr_iznosi, trg_rac_bu_iznosi_zabrana) – račun 5001
| | Naredba | Očekivano (Osnovica / PDV / Ukupno) |
|---|---|---|
| Početno | `SELECT UkupnaOsnovica, UkupanPDV, UkupanIznos FROM Racun WHERE BrojRacuna = 5001` | 8700 / 1740 / 10440 |
| Ispravan INSERT stavke | `INSERT INTO StavkaRacuna (BrojRacuna, RedniBroj, Kolicina, Cena, RabatProcenat, StopaPDV, SifraRU, RedniBrojOperacije) VALUES (5001, <max+1>, 1, 1000, 0, 20, 201, 1)` | 9700 / 1940 / 11640 |
| Ispravan UPDATE stavke | `UPDATE StavkaRacuna SET Cena = 2000 WHERE BrojRacuna = 5001 AND RedniBroj = <nova>` | 10700 / 2140 / 12840 |
| Ispravan DELETE stavke | `DELETE FROM StavkaRacuna WHERE BrojRacuna = 5001 AND RedniBroj = <nova>` | 8700 / 1740 / 10440 |
| Neispravan – ručna izmena sume | `UPDATE Racun SET UkupanIznos = 5 WHERE BrojRacuna = 5001` | **ORA-20012: Ukupni iznosi računa se ne menjaju direktno (računaju se iz stavki).** |
| Neispravan – premeštanje stavke | `UPDATE StavkaRacuna SET BrojRacuna = 5002 WHERE BrojRacuna = 5001 AND RedniBroj = 1` | **ORA-20001: StavkaRacuna.BrojRacuna je deo primarnog ključa i ne može se menjati.** (triger trg_sr_bu_zabrana iz faze 2) |
| Nov račun | INSERT u Racun bez stavki | sume = 0 (DEFAULT) |

---

## 4. Šta aplikacija treba da omogući (za demonstraciju ove faze)

Opšte (iz BP3_Implementacija_projekta_2026): samo SQL bez ORM-a, parametrizovane naredbe, prikaz **originalne poruke SUBP-a** (ceo tekst ORA-…), bez dodatnih validacija u aplikaciji.

1. **EXPLAIN PLAN ekran** – izvršava `EXPLAIN PLAN FOR <upit>` pa `SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY)` i prikazuje izlaz u monospace fontu (inače se tabela plana raspadne). Najbolje sa unapred spremljenim upitima iz sekcije 3 (indeksi, particije, zapisnik) + mogućnost unosa sopstvenog upita.
2. **Pregled indeksa i particija** – upiti nad `user_indexes` / `user_ind_columns` i `user_tab_partitions` (partition_name, high_value, num_rows) + dugme za `DBMS_STATS.GATHER_TABLE_STATS`.
3. **Poziv procedure p_izmeni_sifre_rj** – polje za tekst (vrednosti odvojene `;`), poziv kao `BEGIN p_izmeni_sifre_rj(:v); END;` sa bind parametrom; posle poziva prikaz trenutnog `search_condition` za `CHK_TREB_RJ`. Upozorenje u UI da poziv radi COMMIT.
4. **CRUD nad Trebovanje** – RadnaJedinica kao **slobodan tekst** (ne padajuća lista koja bi sprečila grešku – baza mora da odbije). Opciono samo informativni prikaz trenutno dozvoljenih vrednosti iz user_constraints.
5. **CRUD nad pogledom ZapisnikPun** (unos kroz pogled → prikaz obe tabele) i nad Zapisnik / ZapisnikNapomene posebno.
6. **CRUD nad StavkaRacuna** sa automatskim osvežavanjem prikaza zaglavlja računa (UkupnaOsnovica / UkupanPDV / UkupanIznos) posle svake operacije; **izmena zaglavlja Racun mora dozvoliti i polja suma** da bi se video ORA-20012.
7. **Upit nad particijom** – npr. `SELECT … FROM Racun PARTITION FOR (:datum)` ili pregled računa za izabranu godinu.
8. **Upravljanje transakcijom** – dugmad COMMIT / ROLLBACK (ili isključen autocommit), da se test scenariji mogu poništiti; drajveri obično rade autocommit po defaultu.
9. Prikaz celog steka grešaka (ORA-20xxx + ORA-06512 + ORA-04088), ne samo prve linije.

---

## 5. Odstupanja od plana i bitne odluke

**Indeksi**
- Planirani tipovi bitmap, skip scan, unique na Racun(BrojNaloga) i FBI `UPPER(RegistarskiBroj)` – **odbačeni** kao nesmisleni za ovaj sistem (OLTP; tablice su uvek velikim slovima; skip scan veštački). Odluka: smislenost ispred pokrivanja svih tipova.
- **Indeks nad funkcijom TRUNC(DatumKreiranja) namerno NIJE kreiran** – redundantan uz običan indeks; upit za dan se piše kao opseg.
- „Dva različita tipa“ = B*-stablo (jedna kolona) + kompozitni (prema 3P slajd 39 i 4P „višedimenzionalni“).

**Particionisanje**
- Racun particionisan postojećom naredbom `ALTER TABLE Racun MODIFY PARTITION BY … ONLINE` (tabela nije kreirana iznova; FK, trigeri i podaci ostali). U dokumentu je bez ONLINE.
- Automatske particije **nisu preimenovane** (SYS_P…).
- Vertikalno: `ALTER TABLE Zapisnik MOVE` je pokrenut **bez ONLINE**, pa je `PK_ZAPISNIK` postao UNUSABLE (ORA-01502 pri unosu) → popravljeno `ALTER INDEX PK_ZAPISNIK REBUILD`.
- `LiceKojeJeDovezloVozilo` ostala u osnovnoj tabeli Zapisnik (kratka, deo osnovnih podataka).
- **Postoji samo INSTEAD OF INSERT** nad ZapisnikPun. Oracle dozvoljava UPDATE i DELETE kroz pogled jer je Zapisnik key-preserved tabela u LEFT JOIN-u. UPDATE kolona iz Zapisnik radi direktno; UPDATE kolona iz ZapisnikNapomene (outer-joined) → ORA-01763. DELETE radi direktno (CASCADE briše ZapisnikNapomene); blokira se samo ako postoje deca u KonstatovanoStanje (ORA-02292, FK_KS_ZAPISNIK). INSTEAD OF UPDATE/DELETE trigeri NISU potrebni za osnovnu funkcionalnost.
- DDL podele Zapisnika i komentari ispod screenshotova namerno izostavljeni iz Word dokumenta (brani se usmeno).

**Hard-Coded Values**
- Kandidati Magacin, VrstaStanja, Oprema, Mesto odbačeni (VrstaStanja/Oprema bi poništile denormalizacije B1/B2).
- Prva verzija: CHECK nad brojevima `SifraRJ IN (311…314)` + procedura sa brojevima. **Konačna verzija:** tekstualne vrednosti „šifra - naziv“ u novoj koloni RadnaJedinica (da naziv ne nestane iz baze; slajd 17), SifraRJ obrisana, procedura prepravljena (`p_vrednosti`, separator `;`).
- Jedino postojeće trebovanje prebačeno sa RJ 1 („Mehanička radionica“) na '0311 - RJ Servis Peugeot'.
- Šifra 0311 i naziv preuzeti sa dokumenta trebovanja; **0312–0314 su izmišljene** (marke Opel/Honda i vulkanizer sa javnog profila Car Box-a; spisak RJ nije javno objavljen).

**Storing Derivable Values**
- Čuvaju se samo 3 sume na zaglavlju računa. **Ne čuvaju se:** iznosi stavki (jeftini), Materijal/Rad, Uplaćen avans/Preostalo za uplatu (zavise od drugog dokumenta), sume predračuna i avansnog računa (isti obrazac – samo napomena).
- Postojeći računi jednom popunjeni UPDATE-om pre kreiranja trigera.
- Rezervna tehnika (Repeating Single Detail – Vozilo.DatumPoslednjegServisa) nije rađena.

**Za skripte završne faze (01_tipovi … 08_podaci, 00_brisanje)**
- `CREATE TABLE` skripta **nije sačuvana u projektu** – izvući DDL iz baze (`DBMS_METADATA.GET_DDL` ili SQL Developer → Export).
- U konačnoj šemi kreirati objekte **direktno u konačnom obliku**: Racun sa `PARTITION BY RANGE … INTERVAL` u CREATE TABLE; Zapisnik bez napomena + ZapisnikNapomene; Trebovanje sa RadnaJedinica + chk_treb_rj; **bez** tabele RadnaJedinica; kolone suma na Racun sa DEFAULT 0.
- Generisani test podaci treba da uđu u 08_podaci.sql (skripte za generisanje su iz razgovora – PL/SQL petlje i INSERT…SELECT; nije ih u projektu).
- Imena SYS_P… particija biće drugačija posle rekreiranja – ne oslanjati se na njih u aplikaciji (koristiti `PARTITION FOR`).
