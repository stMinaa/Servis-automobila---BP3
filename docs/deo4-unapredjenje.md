# Servis automobila (BP3) – Unapređenje baze (4a, 4b) – tehnički summary

Okruženje: Oracle AI Database 26ai Free (23.26), Windows, šema SERVIS u FREEPDB1 (localhost:1521/FREEPDB1).
Python 3.14 + sentence-transformers 6.3 + oracledb 26.1 (thin mode).

---

## 1–2. Objekti u bazi

### 4a – Dokumentni model (JSON)

| Objekat | Tip | Šta radi |
|---|---|---|
| `Vozilo.TehnickiPodaci` | kolona tipa `JSON` | Čuva tehničke podatke vozila; struktura zavisi od vrste pogona (benzin/dizel: zapreminaL, euroNorma; električno: baterijaKWh, dometKm; hibrid: oba). |
| `CHK_VOZ_TEHNICKI_PODACI` | CHECK ograničenje (`IS JSON VALIDATE` + JSON šema) | Obavezna polja `gorivo` (benzin, dizel, hibrid, elektricni) i `snagaKW` (broj > 0); zapreminaL, baterijaKWh, dometKm su brojevi > 0; euroNorma je tekst; menjac je manuelni/automatski. |

Ključevi u JSON-u: `gorivo`, `snagaKW`, `zapreminaL`, `euroNorma`, `baterijaKWh`, `dometKm`, `menjac`.

Hibridni upit (4a):
```sql
SELECT rn.BrojNaloga, rn.DatumKreiranja, k.Naziv AS Komitent, v.Model,
       JSON_VALUE(v.TehnickiPodaci, '$.baterijaKWh' RETURNING NUMBER) AS BaterijaKWh,
       JSON_VALUE(v.TehnickiPodaci, '$.dometKm'     RETURNING NUMBER) AS DometKm
FROM RadniNalog rn
JOIN Komitent k ON k.SifraKomitenta = rn.SifraKomitenta
JOIN Vozilo   v ON v.BrojSasije     = rn.BrojSasije
WHERE JSON_VALUE(v.TehnickiPodaci, '$.gorivo') = 'elektricni'
ORDER BY rn.DatumKreiranja DESC
FETCH FIRST 20 ROWS ONLY;
```

### 4b – Vektorska pretraga

| Objekat | Tip | Šta radi |
|---|---|---|
| `RadniNalog.Embedding` | kolona `VECTOR(384, FLOAT32)` | Vektorska reprezentacija `OpisNeispravnosti` (model intfloat/multilingual-e5-small). |
| `TRG_RN_BU_OPIS_EMBEDDING` | triger BEFORE UPDATE OF OpisNeispravnosti, FOR EACH ROW, sa WHEN | Kad se opis stvarno promeni, postavlja `Embedding` na NULL (stari vektor više ne važi). |
| `RN_EMBEDDING_IDX` | vektorski indeks HNSW (`INMEMORY NEIGHBOR GRAPH`, `DISTANCE COSINE`, `TARGET ACCURACY 95`) | Približna (ANN) pretraga najsličnijih vektora; podrazumevani PARAMETERS. |
| `D:\oracle\embedding.py` | Python skript (van baze) | Računa vektore za sve naloge sa `Embedding IS NULL` (po različitim opisima) i upisuje ih UPDATE-om sa bind parametrima. |

Pretraga (4b):
```sql
SELECT rn.BrojNaloga, rn.OpisNeispravnosti,
       ROUND(VECTOR_DISTANCE(rn.Embedding, :upit_vektor, COSINE), 3) AS udaljenost
FROM RadniNalog rn
ORDER BY VECTOR_DISTANCE(rn.Embedding, :upit_vektor, COSINE)
FETCH APPROX FIRST 10 ROWS ONLY WITH TARGET ACCURACY 90;
```
U SQL konzoli se umesto `:upit_vektor` koristi skalarni podupit
`(SELECT Embedding FROM RadniNalog WHERE OpisNeispravnosti = 'Buka iz motora')`.

Sistemska postavka (nije objekat šeme): `vector_memory_size = 256M` (SPFILE, CDB$ROOT, posle restarta).

Novih procedura, funkcija, paketa, pogleda, particija i tipova u ovoj fazi nema.

---

## 3. Test scenariji

Tačan broj i tekst grešaka označenih sa (proveriti) upisati iz SQL Developer-a.

### JSON kolona i šema (4a)
| | Naredba | Očekivano |
|---|---|---|
| ispravno | `UPDATE Vozilo SET TehnickiPodaci = '{"gorivo":"elektricni","snagaKW":150,"baterijaKWh":77,"dometKm":420,"menjac":"automatski"}' WHERE Model = 'VW Golf 8';` (pa ROLLBACK) | 1 row updated |
| neispravno – gorivo | `UPDATE Vozilo SET TehnickiPodaci = '{"gorivo":"gas","snagaKW":90}' WHERE Model = 'VW Golf 8';` | greška nad CHK_VOZ_TEHNICKI_PODACI (testirano, broj proveriti) |
| neispravno – nema gorivo | `... '{"snagaKW":90}' ...` | greška nad CHK_VOZ_TEHNICKI_PODACI (testirano) |
| neispravno – snaga nije broj | `... '{"gorivo":"benzin","snagaKW":"devedeset"}' ...` | greška nad CHK_VOZ_TEHNICKI_PODACI (testirano) |
| neispravno – nije JSON | `UPDATE Vozilo SET TehnickiPodaci = 'nije json' WHERE Model = 'VW Golf 8';` | ORA-40441: JSON syntax error (proveriti) |

### Hibridni upit (4a)
| | Naredba | Očekivano |
|---|---|---|
| ispravno | upit iz sekcije 1 | nalozi za električna vozila sa komitentom, baterijom i dometom (rezultat još nije potvrđen) |
| „neispravno“ | isti upit sa `'$.gorivo') = 'gas'` | 0 redova (nema greške; JSON_VALUE nad nepostojećom vrednošću ne vraća ništa) |

### Triger TRG_RN_BU_OPIS_EMBEDDING (4b)
| | Naredba | Očekivano |
|---|---|---|
| promena opisa | `UPDATE RadniNalog SET OpisNeispravnosti = 'Klima ne hladi' WHERE BrojNaloga = 1007;` | Embedding = NULL (pa ROLLBACK) |
| isti opis | `UPDATE RadniNalog SET OpisNeispravnosti = 'Buka iz motora' WHERE BrojNaloga = 1007;` | Embedding ostaje |
| druga kolona | `UPDATE RadniNalog SET DatumPovratkaVozila = SYSDATE WHERE BrojNaloga = 1007;` | Embedding ostaje |

Provera: `SELECT CASE WHEN Embedding IS NULL THEN 'NULL' ELSE 'IMA' END FROM RadniNalog WHERE BrojNaloga = 1007;`

### VECTOR kolona (4b)
| | Naredba | Očekivano |
|---|---|---|
| ispravno | upis vektora od 384 FLOAT32 vrednosti (skript) | upisano |
| neispravno | `UPDATE RadniNalog SET Embedding = TO_VECTOR('[1,2,3]') WHERE BrojNaloga = 1007;` | ORA-51803: broj dimenzija ne odgovara definiciji kolone (proveriti tekst) |

### Vektorski indeks RN_EMBEDDING_IDX (4b)
| | Naredba | Očekivano |
|---|---|---|
| sa indeksom | EXPLAIN PLAN za upit sa `FETCH APPROX` | `VECTOR INDEX HNSW SCAN  RN_EMBEDDING_IDX`, ukupna cena 2 |
| bez indeksa | isti upit sa `FETCH EXACT` (ili pre kreiranja indeksa) | `TABLE ACCESS FULL` + `SORT ORDER BY STOPKEY` nad 50.007 redova, cena 630 |
| bez memorije | `CREATE VECTOR INDEX ...` dok je vector_memory_size = 0 | ORA-51962: The vector memory area is out of space for the current container. |

Primer rezultata (upit „Buka iz motora“): 1007 Buka iz motora 0; 1003 Upaljena lampica motora 0.075; 1006 Vozilo ne pali, lampica motora 0.097; zatim „Motor trokira na leru“ 0.1.

---

## 4. Šta aplikacija treba da omogući

- **CRUD nad Vozilo**: TehnickiPodaci se prikazuje i unosi kao JSON tekst; aplikacija ne validira JSON, nego prikazuje originalnu grešku SUBP-a (šema, sintaksa).
- **Stavka menija „4a – hibridni upit“**: parametar `gorivo` (bind), prikaz rezultata.
- **Stavka menija „4b – pretraga sličnih kvarova”**: korisnik unosi slobodan tekst; aplikacija računa vektor **istim modelom** `intfloat/multilingual-e5-small` sa `normalize_embeddings=True` (**bez prefiksa** – vektori u bazi su pravljeni bez prefiksa), šalje ga kao `:upit_vektor` (`array.array(“f”, v)`), prikazuje BrojNaloga, opis i udaljenost.
- **Unos/izmena RadniNalog**: kad se unese ili promeni OpisNeispravnosti, aplikacija računa Embedding. Izmenu bez novog vektora triger poništava (NULL). **Važi pravilo iz CLAUDE.md:** vektor se upisuje posebnim UPDATE-om posle korisnikove naredbe, ne u istom UPDATE-u sa opisom (triger bi ga poništio).
- **Prikaz plana izvršavanja**: dugme/stavka koja izvrši `EXPLAIN PLAN FOR <upit>` i prikaže `DBMS_XPLAN.DISPLAY` (APPROX vs EXACT).
- **Prikaz VECTOR kolone kao teksta** (npr. skraćeno ili `VECTOR_DIMENSION_COUNT(Embedding)`).
- Sve naredbe parametrizovane, bez ORM-a.

---

## 5. Odstupanja od plana i odluke

- **4a model**: izabran JSON. Graf odbačen (nema potrebe za putanjama). Objektno-relaciona hijerarhija RobaUsluga odbačena: previše FK-ova i trigera iz delova 2–3 zavisi od nje.
- **4a podaci**: tehnički podaci su novi zahtev (proširenje). 6 pravih vozila ručno, 10.000 generisanih („Model 0–49“) po `MOD(broj modela, 4)`: 0 benzin, 1 dizel, 2 hibrid, 3 električni (≈2.600/2.600/2.400/2.400). Unos podataka nije u dokumentu.
- **4a izostavljeno**: indeks nad JSON-om (gorivo ima 4 vrednosti, nije selektivan), JSON_TRANSFORM i Duality View (opciono, nije traženo).
- **4b podaci**: generisani opisi „Generisani nalog N“ zamenjeni sa 48 realnih opisa u 8 grupa, raspoređenih po `MOD(BrojNaloga, 48)`; uz 7 pravih ukupno 55 različitih opisa, ≈50.000 naloga.
- **ONNX u bazi nije moguć**: `DBMS_VECTOR.LOAD_ONNX_MODEL` vraća ORA-40216 (feature not supported) na Windows verziji. Prešlo se na pristup iz 5P (slajd 48): vektore računa Python, a baza čuva vektore, indeks i pretragu. Grantovi i direktorijum ONNX_DIR uklonjeni.
- **Model**: prvo paraphrase-multilingual-MiniLM-L12-v2 (slab redosled za srpski), zamenjen sa intfloat/multilingual-e5-small (384 dim, prefiks „query: “).
- **Memorija**: HNSW zahteva `vector_memory_size`; postavljeno na 256M kao SYSTEM na FREE (CDB$ROOT) + restart OracleServiceFREE.
- **Upitni vektor**: mora biti konstanta, bind ili skalarni podupit. Kao tabela u FROM delu (kartezijev proizvod) indeks se ne koristi.
- **HNSW PARAMETERS** (NEIGHBORS, EFCONSTRUCTION) izostavljeni; Oracle bira na osnovu TARGET ACCURACY.
- **Novi nalozi** nemaju vektor dok ga aplikacija ili skript ne izračunaju; ne pojavljuju se u pretrazi.

### Otvoreno
- Potvrditi da hibridni upit 4a vraća redove (screenshot u dokument).
- Potvrditi da je TRG_RN_BU_OPIS_EMBEDDING kreiran i testiran.
- Izmeniti embedding.py da obrađuje samo `Embedding IS NULL`.
- Naslove u dokumentu uskladiti sa novim šablonom.
