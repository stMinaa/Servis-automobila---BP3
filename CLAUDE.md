# Servis automobila – BP3, deo 5: Implementacija sistema

Završna faza projekta iz Baza podataka 3. Baza je gotova (delovi 2–4). Pravimo **veb aplikaciju
koja služi isključivo kao alat za testiranje baze**: iz menija se mora pokrenuti svaki objekat
baze i videti rezultat ili originalna poruka SUBP-a.

## Okruženje

- Oracle AI Database 26ai Free (23.26), lokalno na Windows-u, `localhost:1521/FREEPDB1`, šema `SERVIS`
- Python 3.14, `oracledb` 26.1 (thin mode), `sentence-transformers` 6.3 – već instalirano i radi
- Postojeća skripta za embeddinge: `D:\oracle\embedding.py`
- Imena objekata u bazi su bez dijakritika (`BrojPredracuna`, `Racun`, `SifraRU`…), a podaci
  sadrže č, ć, ž, š, đ → sve u UTF-8

## Dokumentacija u ovom folderu – pročitaj pre rada

- `docs/baza-pregled.md` – pregled cele baze, svi kodovi grešaka, upiti za proveru imena (pogl. 6)
- `docs/deo2-denormalizacija.md` – 7 kopija, 21 triger, `pkg_denorm`, test scenariji
- `docs/deo3-optimizacija.md` – indeksi, particionisanje, ZapisnikPun, Hard-Coded Values, sume računa
- `docs/deo4-unapredjenje.md` – JSON (4a) i vektorska pretraga (4b)
- `sql/Trigeri - denormalizacija (Oracle).sql`, `sql/Demo odbrana - trigeri.sql`
- `BP3_Implementacija_projekta_2026.pdf` – zahtevi predmeta

Ako se dokumenti međusobno ne slažu ili ime nije potvrđeno (oznaka ⚠ / „proveriti“), **izvor
istine je baza** – proveri upitom nad `user_objects`, `user_constraints`, `user_tab_columns`.

## Pravila predmeta (obavezna)

1. **Samo SQL, bez ORM-a.** `python-oracledb` i ručno pisane SQL / PL/SQL naredbe.
2. **Parametrizovane naredbe** (`:ime`). Vrednosti se nikad ne spajaju u tekst naredbe. Imena
   tabela/kolona smeju u tekst samo ako su prethodno pronađena u rečniku podataka.
3. **Bez ikakvih validacija u aplikaciji**: nema `required`/`min`/`pattern`, nema padajućih lista
   koje ograničavaju izbor, nema zaključanih ni sakrivenih polja, nema JS provera. Svaku pogrešnu
   vrednost mora da odbije baza. Sva polja su `<input type="text">` ili `<textarea>` – bez
   `type="number"`, `disabled`, `readOnly`, `select`-a koji ograničava izbor, biblioteka za
   validaciju formi.
4. **Poruka SUBP-a u originalu i u celini** – ceo tekst greške, uključujući `ORA-06512` i
   `ORA-04088` linije, plus SQL koji je izvršen i vrednosti bind promenljivih. Za uspeh: broj redova.
5. **Prikaz, unos, izmena i brisanje u svim tabelama i pogledima.**
6. Deo 4: JSON i VECTOR prikazuju se kao tekst; hibridni upit (4a) i vektorska pretraga (4b) su
   posebne stavke menija.
7. Izgled i arhitektura se ne ocenjuju. Kod mora biti **jednostavan i čitljiv** – studentkinja ga
   na odbrani objašnjava i menja uživo. Bez slojeva, obrazaca, klasa koje nisu potrebne.

## Stek i ključne odluke

- **Backend: Flask kao JSON API** (bez Jinja šablona). **Frontend: React (Vite, JavaScript,
  bez TypeScript-a), običan CSS, bez UI biblioteka.** Front je urađen po skillu
  `.claude/skills/ui-servis/SKILL.md` – vizuelni sistem, raspored, klase i UX pravila tog
  skilla važe za sve stranice i komponente.
- **Struktura projekta:**
  - `backend/` – `app.py` (API rute), `db.py` (jedna trajna konekcija, autocommit isključen,
    izvršavanje, hvatanje grešaka), `recnik.py` (rečnik podataka), `upiti.py` (svi unapred
    spremljeni SQL upiti), `testovi.py`, `embedding.py` (model za 4b). Tu su i `.venv/`,
    `requirements.txt`, `.env`, `test_konekcija.py`.
  - `frontend/` – Vite + React: `src/api.js` (jedan fetch wrapper), `src/pages/` (jedna
    stranica po stavci menija), `src/components/` (`Tabela`, `Forma`, `PorukaBaze`,
    `TransakcijaBar`).
  - `backend/primeri.py` – podaci za stranicu „Kaskade pre/posle" (trigeri, tabele, probe).
  - `backend/testovi.py` – stub (probe su premeštene u primeri.py).
- **Jedna trajna konekcija, autocommit isključen.** Aplikacija je za jednog korisnika (demo), pa
  se drži jedna globalna konekcija između zahteva – inače se nepotvrđena transakcija gubi između
  dva klika. Pokretati Flask sa `threaded=False`. Isto važi i za `pkg_denorm.g_kaskada`,
  koja je po sesiji.
- **TransakcijaBar** na vrhu svake stranice: oznaka nepotvrđene transakcije + dugmad COMMIT i
  ROLLBACK (`POST /api/commit`, `POST /api/rollback`).
- **Svaki odgovor API-ja** vraća izvršeni SQL, bind vrednosti i ili broj redova ili ceo tekst
  ORA greške – prikazati u `PorukaBaze` komponenti.
- **Pokretanje:** Flask na portu 5000 sa `threaded=False`; frontend `npm run dev` sa Vite
  proxy-jem `/api → localhost:5000`.
- **Sve tabele ostaju u bazi i aplikaciji, ne pravimo posebnu šemu.** Na pocetnoj stranici
  postoji vizuelna podela: `GLAVNE_TABELE` (plava ivica, oznaka „glavna"), `FK_TABELE` (oznaka
  „FK"), ostale bez oznake. Lista se nalazi u `backend/recnik.py`.
- **Generički CRUD iz rečnika podataka.** Lista tabela i pogleda iz `user_tables`/`user_views`,
  kolone iz `user_tab_columns`, PK iz `user_constraints`/`user_cons_columns`. Izmena i brisanje
  preko WHERE po svim kolonama PK (radi i za složene ključeve). Za pogled `ZapisnikPun` ključ je
  `BrojZapisnika`. **Lista tabela ne prikazuje interne tabele** – filtrirati
  `WHERE table_name NOT LIKE 'VECTOR$%' AND table_name NOT LIKE 'DR$%' AND table_name NOT LIKE 'BIN$%'`
  (u bazi ih ima 3: `VECTOR$RN_EMBEDDING_IDX$...`).
- **Forme prikazuju sve kolone**, i redundantne/izvedene (`BrojPredracuna`, `BrojNaloga` u stavci
  računa, nazivi, `DatumPocetkaGarancije`, `SifraKomitenta` u avansu, sume računa). Pri unosu,
  **prazno polje se izostavlja iz INSERT-a** (da rade DEFAULT vrednosti i BEFORE trigeri); popunjeno
  polje se šalje kakvo jeste. Pri izmeni se šalju samo promenjena polja – tako `UPDATE OF kolona`
  trigeri reaguju tačno na ono što je korisnik promenio.
- **Posle INSERT/UPDATE red se ponovo čita iz baze** i prikazuje – da se vidi šta je upisao triger.
- **Tipovi**: DATE prikaz i unos `DD.MM.YYYY` (`TO_DATE(:v, 'DD.MM.YYYY')`); JSON kao tekst
  (unos kao string, bez provere u aplikaciji); VECTOR prikazati kao broj dimenzija + prvih nekoliko
  vrednosti, a polje za unos može primiti tekst oblika `[1,2,3]` (`TO_VECTOR(:v)`).

## Meni

1. **Tabele i pogledi** – generički CRUD (gore).
2. **Procedure** – `p_izmeni_sifre_rj`: tekstualno polje (vrednosti odvojene `;`), poziv
   `BEGIN p_izmeni_sifre_rj(:v); END;`, posle poziva prikaz `search_condition` za `CHK_TREB_RJ`.
   Upozorenje u UI: procedura radi DDL → implicitni COMMIT.
3. **Kaskade pre/posle** – rute `/denorm/deo-naloga`, `/denorm/operacija-naloga`,
   `/denorm/stavka-racuna`, `/denorm/zapisnik`, `/denorm/garancija`, `/denorm/avans`.
   Svi koriste istu React komponentu `PrimerDenorm`. Podaci u `primeri.py`.
   Četiri sekcije po primeru:
   a) **Tabela trigera** – kao u Wordu (Tabela | Tip trigera | Kolona | Potreban | Šta radi | Triger | Status);
      ispod: “Ostali trigeri nad ovim tabelama”; iznad kratak opis (dodata kolona, izvor, tehnika, fz).
   b) **Tabele izvora i kopije** – sa CRUD-om, kolone kopije/izvora istaknute, samo ručni podaci,
      filter po ključu.
   c) **Probe trigera** – dugmad ✔/✘ per triger; klik **ne izvršava** nego **upisuje SQL u SQL polje**
      (može više naredbi, npr. unos pa izmena); ispod dugmeta prikaže “Očekivano”.
   d) **SQL polje + Izvrši + PorukaBaze** – textarea sa pre-popunjenim SQL-om (ili slobodan unos);
      “Izvrši” šalje `POST /api/sql`; posle svake naredbe (i uspešne i neuspešne) osvežavaju se tabele.
      Nema automatskog ROLLBACK-a: TransakcijaBar i korisnik biraju COMMIT/ROLLBACK.

   **`backend/primeri.py`** – lista primera, svaki:
   ```python
   {
     “id”: “a2”,
     “naziv”: “A2 – DeoNaloga”,
     “opis”: “...”,           # kratko: kopirana kolona, izvor, tehnika, fz
     “tabele”: [
       {“uloga”: “izvor”,  “ime”: “RADNINALOG”,  “kol_kopija”: [“BROJPREDRACUNA”], “filter_kol”: “BROJNALOGA”},
       {“uloga”: “kopija”, “ime”: “DEONALOGA”,   “kol_kopija”: [“BROJPREDRACUNA”], “filter_kol”: “BROJNALOGA”},
     ],
     “trigeri”: [
       {“naziv”: “TRG_DN_BI”, “tip”: “BEFORE INSERT”, “kolona”: “BROJPREDRACUNA”,
        “potreban”: “DA”, “opis”: “Kopira BrojPredracuna iz RadniNalog pri unosu”, “status”: “POSTOJI”},
       ...
     ],
     “ostali_trigeri”: [“TRG_DN_BU_ZABRANA”],   # trigeri nad istim tabelama van ovog primera
     “probe”: [
       {“id”: “a2-1”, “triger”: “TRG_DN_BI”, “tip”: “ok”,    # ✔
        “naziv”: “UNOS: nalog 1002 → BrojPredracuna = 2”,
        “sql”: “INSERT INTO DeoNaloga ...”,
        “ocekivano”: “BrojPredracuna = 2”},
       {“id”: “a2-2”, “triger”: “TRG_DN_BI”, “tip”: “greska”,  # ✘
        “naziv”: “UNOS: nalog 99999 → ORA-20003”,
        “sql”: “INSERT INTO DeoNaloga ... 99999 ...”,
        “ocekivano”: “ORA-20003: Radni nalog 99999 ne postoji.”},
       ...
     ],
   }
   ```
   Probe su proverene u bazi sa ROLLBACK; tabela provere nalazi se u memoriji projekta.
   Koristiti `BrojNaloga/BrojRacuna = 99999` za ✘ probe “nalog/račun ne postoji” (9999 postoji u generisanim podacima).

4. **Konzistentnost** – upit „DEO 9” iz `sql/Demo odbrana - trigeri.sql` (očekivano 0 u 7 redova) i
   `SELECT trigger_name, table_name, triggering_event, status FROM user_triggers`.
5. **EXPLAIN PLAN** – `EXPLAIN PLAN FOR <upit>` + `SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY)` u
   monospace prikazu; spremni parovi ✔/✘ iz `docs/deo3` i `docs/deo4` (indeksi, particije, Zapisnik,
   APPROX vs EXACT za vektorski indeks) + slobodan unos.
6. **Particije** – `user_tab_partitions` za `RACUN` (ime, high_value, num_rows), dugme za
   `DBMS_STATS.GATHER_TABLE_STATS(USER, 'RACUN')`, upit `... FROM Racun PARTITION FOR (:datum)`.
   Ne oslanjati se na imena `SYS_P…`.
7. **4a – hibridni upit** – upit iz `docs/deo4`, parametar `:gorivo`.
8. **4b – pretraga sličnih kvarova** – korisnik unosi tekst → embedding modelom
   `intfloat/multilingual-e5-small`, **bez prefiksa**, `normalize_embeddings=True` → bind kao
   `array.array(“f”, v)` → upit iz `docs/deo4` (BrojNaloga, opis, udaljenost). Model se učitava
   jednom, pri pokretanju aplikacije.
9. **Izveštaji 3.1 (napredna pretraga)** – 5 upita samo za čitanje (tekst upita je u Word
   dokumentu projekta – tražiti od studentkinje).
10. **Test scenariji** – stub; probe su sada deo stavke 3 (Kaskade pre/posle).
11. **SQL konzola** – slobodna SQL/PL-SQL naredba; `POST /api/sql`.

## Embedding pri izmeni opisa (4b)

Triger `TRG_RN_BU_OPIS_EMBEDDING` postavlja `Embedding` na NULL kad se `OpisNeispravnosti`
promeni. Zato, kada se kroz aplikaciju unese ili promeni opis: **prvo se izvrši korisnikova naredba,
pa posebnim `UPDATE RadniNalog SET Embedding = :v WHERE BrojNaloga = :b`** (taj UPDATE ne okida
triger jer ne menja opis). Ne slati opis i vektor u istom UPDATE-u – triger bi poništio vektor.
Ovo prikazati korisniku kao drugu, zasebnu SQL naredbu.

## Fajlovi za embedding (4b)

- **`backend/embedding.py`** – jedino mesto sa modelom, prefiksom i normalizacijom.
  Eksportuje `napravi_vektor(tekst) → array.array("f", ...)`.
  Koristi ga Flask (pretraga) i skripta ispod.
  Vektori u bazi su kreirani **bez prefiksa** (`D:\oracle\embedding.py` → ne menjati).
  `napravi_vektor()` mora koristiti isti pristup da bi cosine udaljenost bila 0 za tačno poklapanje.

- **`backend/skripte/popuni_embeddinge.py`** – jednokratna skripta koja popunjava
  sve naloge sa `Embedding IS NULL`. Importuje `napravi_vektor` iz `backend/embedding.py`.
  Pokretanje: `cd backend && .venv\Scripts\python skripte\popuni_embeddinge.py`

- **`D:\oracle\embedding.py`** – originalna skripta (arhiva). Ne menjati, ne brisati.

## Otvorene stavke (pitati pre nego što se radi)

- `ZapisnikPun` ima samo INSTEAD OF INSERT. Prezentacija traži izmenu i brisanje kroz sve
  poglede → predlog: dodati INSTEAD OF UPDATE i INSTEAD OF DELETE trigere. **Ne kreirati bez
  dogovora.**
- Skripte za predaju `00_brisanje.sql` … `08_podaci.sql` ne postoje (CREATE TABLE skripta nije
  sačuvana). Plan: izvući DDL iz baze (`DBMS_METADATA.GET_DDL`) i složiti u konačni oblik (Racun
  odmah particionisan, Zapisnik + ZapisnikNapomene, bez RadnaJedinica, sume sa DEFAULT 0…). Radi
  se posle aplikacije.
- Demo skripta očekuje 21 triger; u bazi ih sada ima 25 (+ `trg_sr_iznosi`,
  `trg_rac_bu_iznosi_zabrana`, `trg_zapisnikpun_ins`, `TRG_RN_BU_OPIS_EMBEDDING`).

## Način rada

- Korak po korak; posle svakog koraka kratko objasni šta je urađeno i kako se testira. Ne raditi
  više velikih koraka odjednom bez dogovora.
- **Ne menjati ništa u bazi** (DDL, podatke, podešavanja) bez pitanja. Za probu koristiti ROLLBACK.
- Odgovarati na srpskom (latinica).

## Redosled izrade

1. Backend: `db.py` + konekcija + `/api/tabele` i `/api/pogledi`. Frontend: Vite projekat,
   `api.js`, `TransakcijaBar`, početna stranica sa listom tabela i pogleda.
2. Prikaz tabele → unos → izmena → brisanje (generički), `PorukaBaze`, COMMIT/ROLLBACK
3. Procedure, Konzistentnost, EXPLAIN PLAN, Particije
4. 4a i 4b
5. Kaskade pre/posle, Test scenariji, Izveštaji 3.1, SQL konzola
