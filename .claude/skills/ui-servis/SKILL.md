---
name: ui-servis
description: Pravila izgleda, UX-a i pristupačnosti za React front aplikacije Servis automobila (BP3). Koristi kad praviš ili menjaš bilo koju stranicu, komponentu ili CSS u frontend/.
---

# UI i UX za aplikaciju Servis automobila

Aplikacija je **alat za testiranje baze** koji se koristi uživo na odbrani. Dobar UI ovde znači:
- odmah se vidi koju naredbu je aplikacija poslala i šta je baza vratila
- uvek se zna da li postoji nepotvrđena transakcija
- ništa ne iznenađuje: isto se ponaša isto na svakoj stranici

Izgled je miran i uredan, kao administratorski alat, bez ukrasa.

---

## 0. Pravila predmeta imaju prednost nad svim ostalim

UI ne sme da sakrije, zaključa ili ograniči unos:
- sva polja su `<input type="text">` ili `<textarea>`; nema `required`, `type="number"`,
  `type="date"`, `pattern`, `min/max`, `maxLength`, `disabled`, `readOnly`, ni `<select>` koji
  ograničava izbor
- nema provere vrednosti u JS-u pre slanja i nema dugmeta koje je sivo dok forma „nije ispravna”
- greška baze se nikad ne skraćuje, ne prevodi i ne „ulepšava”; nema toast-a koji sam nestane

Ako neko UX pravilo ispod dolazi u sukob sa ovim, **ovo pobeđuje**. Primer: standardni UX bi
validirao datum u formi – ovde to radi baza, a UI samo jasno prikaže njen odgovor.

---

## 1. Raspored i navigacija

**Levi meni** (~220–240px, ceo ekran po visini). Sadržaj i redosled stavki određuje
studentkinja (vidi CLAUDE.md) – ovaj skill ne propisuje stavke, samo kako meni izgleda i radi:
- naslovi grupa sitno sivo; podnaslovi sivi; stavke uvučene
- aktivna stavka: svetloplava pozadina + plava leva traka 2px + plav tekst
- meni je `<nav aria-label="Glavni meni">`, stavke su prave veze (`<a>` / `NavLink`), ne `div` sa onClick

**Svaka stranica ima svoj URL** (npr. `/denorm/stavka-racuna`, `/opt/indeksi`):
- osvežavanje stranice (F5) vraća na istu stranicu, dugme Nazad u pregledaču radi
- `document.title` = naziv stranice + „ · Servis automobila” (vidi se u tabu)
- filter i stranica paginacije idu u URL (`?filter=1001&strana=2`), da se posle F5 ne izgube

**Zaglavlje stranice**: naslov kao u Wordu (`<h1>`), ispod jedan red šta stranica radi, pa sekcije
sa naslovima `<h2>` („1 · Tabela trigera”, „2 · Izvor i kopija”…). Hijerarhija naslova bez preskakanja.

**TransakcijaBar** – sticky traka na vrhu sadržaja, uvek na istom mestu:
- bez izmena: siva „Nema nepotvrđenih izmena”
- otvorena transakcija: žuta „⚠ Nepotvrđena transakcija” + **COMMIT** i **ROLLBACK**
- posle COMMIT/ROLLBACK 2–3 s piše „Potvrđeno” / „Poništeno”, pa se vraća u sivo
- stanje se čita iz baze (`DBMS_TRANSACTION.LOCAL_TRANSACTION_ID`) posle svake naredbe

Maksimalna širina sadržaja ~1200px. Ciljni ekran: laptop 1366×768 i veći – ništa važno ne sme
da bude van ekrana bez skrola koji se vidi.

---

## 2. Povratna informacija (najvažnije za ovaj projekat)

**Svaka akcija ima vidljiv odgovor** – nikad ne sme da se desi da korisnik klikne i ništa se ne vidi.

1. **Dok traje zahtev**: dugme menja tekst u „Izvršava se…” i dobija `aria-busy="true"`;
   drugi klik dok zahtev traje se ignoriše (ovo nije validacija podataka, nego zaštita od
   duplog slanja). Ako traje duže od ~1 s, prikaži i tekst „Čeka se odgovor baze…”.
2. **Kad stigne odgovor**: panel „Odgovor baze” se pojavi **odmah ispod dugmeta** koje je
   pokrenulo naredbu i stranica se skroluje do njega ako nije u vidu.
3. **Panel je `aria-live="polite"`** (greška: `role="alert"`), da ga čitač ekrana pročita.
4. **Panel ostaje** dok se ne pokrene sledeća naredba. Ne nestaje sam.
5. **Mrežna greška / backend ne radi**: poseban panel „Aplikacija ne može da dobije odgovor
   od servera” – jasno odvojen od ORA grešaka, da se ne pomisli da je baza odbila naredbu.

**Panel „Odgovor baze” (PorukaBaze)** – ista komponenta svuda:
- izvršeni SQL u monospace-u, ispod bind vrednosti (`:broj = 1001`), dugme **Kopiraj SQL**
- uspeh: zelena leva traka 3px, „✔ Uspešno – 1 red izmenjen” / „3 reda vraćena”
- greška: crvena leva traka 3px, „✘ Greška baze”, pa **ORA kod podebljan u prvom redu**, ispod
  ceo tekst u monospace-u sa `white-space: pre-wrap` (uključujući `ORA-06512` / `ORA-04088`)
- kod više naredbi: jedan panel po naredbi, numerisani („Naredba 1 od 2”)
- uz probe: pored rezultata „Očekivano: …”, da se poređenje vidi na prvi pogled
- **boja nikad nije jedini nosilac značenja**: uvek i ikonica ✔/✘ i reč „Uspešno”/„Greška”

---

## 3. Forme

- svaka labela je vezana za polje (`<label htmlFor=…>` + `id`); klik na labelu fokusira polje
- labela = naziv kolone tačno kao u bazi; ispod sitno sivo tip: `NUMBER(12,2)`, `DATE (DD.MM.YYYY)`
- oznake (samo informativne, polje ostaje izmenljivo): „PK”, „održava triger”
- placeholder nije zamena za labelu; ako postoji, to je primer formata („15.03.2024”), ne uputstvo
- dve kolone na širem ekranu, jedna na užem; redosled tabulatora = redosled čitanja (levo→desno, gore→dole)
- pri otvaranju forme fokus ide na prvo polje
- **Enter** u polju šalje formu, **Esc** zatvara formu bez slanja
- **posle greške baze forma ostaje otvorena i vrednosti ostaju upisane** – korisnik ispravi jedno
  polje i pošalje ponovo, ne kuca sve iz početka
- posle uspeha forma se zatvori, a izmenjen/dodat red se kratko istakne u tabeli (svetla pozadina ~2 s)
- JSON i duge tekstualne kolone: `<textarea>` u monospace-u, dovoljno visoka (min. 5 redova)
- dugmad: primarno **Sačuvaj** (tekst kaže šta radi: „Sačuvaj (INSERT)” / „Sačuvaj (UPDATE)”),
  sporedno **Odustani**; primarno dugme je uvek na istom mestu (dole levo ili dole desno – izabrati
  jednom i držati se toga)

---

## 4. Tabele

- prava `<table>` sa `<thead>`, `<th scope="col">`; nazivi kolona tačno kao u bazi
- zaglavlje sticky, svetlo siva pozadina; zebra redovi i hover
- brojevi desno, tekst levo, datumi `DD.MM.YYYY`, `NULL` sivo iskošeno *null*
- duge vrednosti (JSON, napomene) skraćene na ~60 znakova sa „…”; ceo sadržaj na klik
  (prošireni red ili panel), ne samo `title` tooltip – tooltip ne radi tastaturom
- VECTOR: „384 dim · [0.012, -0.044, …]”
- horizontalni skrol unutar okvira tabele, ne cele stranice
- **iznad tabele**: „Prikazano 1–20 od 50.007 redova”, paginacija **20 po strani** sa
  Prva · Prethodna · broj strane · Sledeća · Poslednja
- **prazno stanje**: umesto prazne tabele tekst „Nema redova za ovaj filter.” + koji filter je aktivan
- **učitavanje**: „Učitava se…” na mestu tabele, bez skakanja rasporeda
- dugmad u redu: **Izmeni** i **Obriši**, uvek ista kolona (poslednja), isti redosled
- Obriši bez „da li ste sigurni” (ROLLBACK je zaštita), ali posle brisanja panel kaže tačno šta
  je obrisano (SQL sa ključem)
- istaknute kolone (kopija/izvor) imaju žutu pozadinu **i** oznaku u zaglavlju („kopija”, „izvor”) –
  ne samo boju

---

## 5. Probe i SQL polje

- probe grupisane po objektu (triger, indeks, procedura); u grupi prvo ✔ pa ✘
- dugme probe ima ikonicu i reči („✘ Ručna izmena kopije”), ne samo ikonicu
- klik na probu **samo upisuje** SQL u polje i prikazuje „Očekivano” – ne izvršava;
  poslednja kliknuta proba je vizuelno označena
- SQL polje: monospace, min. 4 reda, može da se menja; **Ctrl+Enter** = Izvrši
- EXPLAIN izlaz (`DBMS_XPLAN.DISPLAY`) u monospace bloku sa `white-space: pre` i horizontalnim
  skrolom – inače se tabela plana raspadne

---

## 6. Pristupačnost (osnovni WCAG 2.2 AA)

- kontrast teksta najmanje 4.5:1 (sitan sivi tekst ne svetliji od `#59636e` na belom)
- **vidljiv fokus** na svim interaktivnim elementima (`:focus-visible` – plavi obod 2px);
  nikad `outline: none` bez zamene
- sve se može uraditi tastaturom: Tab kroz meni, dugmad, polja; Enter/Space aktivira dugme
- interaktivni elementi su `<button>` / `<a>`, ne `div` sa onClick
- dugmad i veze najmanje 24×24px površine za klik
- ikonica bez teksta mora imati `aria-label`
- ništa ne treperi i ne pomera se samo od sebe (osim kratkog isticanja reda posle uspeha)

---

## 7. Doslednost (proveri pre nego što završiš stranicu)

- [ ] isti obrazac kao ostale stranice iste celine (naslov → opis → sekcije istim redom)
- [ ] isti nazivi akcija svuda: Dodaj, Izmeni, Obriši, Sačuvaj, Odustani, Izvrši, COMMIT, ROLLBACK
- [ ] isti format datuma, brojeva i NULL-a svuda
- [ ] svaka akcija daje vidljiv odgovor (uspeh, greška baze ili greška servera)
- [ ] posle greške forma zadržava vrednosti
- [ ] stranica radi samo tastaturom i fokus se vidi
- [ ] F5 vraća na isto mesto (URL)
- [ ] nijedno pravilo iz tačke 0 nije prekršeno

---

## 8. Vizuelni sistem (obični CSS, `frontend/src/index.css`)

Sve preko CSS promenljivih u `:root`:
- font: `system-ui, "Segoe UI", sans-serif`, 14px; monospace: `Consolas, "Cascadia Mono", monospace`, 13px
- boje: pozadina `#f6f7f9`, površine `#ffffff`, tekst `#1f2328`, sporedni tekst `#59636e`,
  ivice `#d1d9e0`, akcenat `#2f5d8a`, uspeh `#1a7f37`, greška `#cf222e`, upozorenje `#9a6700`
- razmaci po skali 4 / 8 / 12 / 16 / 24 / 32px; zaobljenja 6px; senke samo vrlo blage
- dugmad: primarno (akcenat, puno), sporedno (okvir), opasno (crveni tekst/okvir) za ROLLBACK i Obriši
- sve oznake i tekstovi u UI-ju su na srpskom (latinica)

Bez UI biblioteka i bez ikonica iz paketa; ✔ ✘ ⚠ kao obični znakovi su dovoljni.

## 9. Kod

- stilovi u `index.css` (+ po potrebi CSS fajl uz komponentu), bez inline stilova razbacanih po JSX-u
- klase sa jasnim imenima: `.meni`, `.transakcija-bar`, `.panel-odgovor`, `.panel-odgovor--greska`
- komponente kratke i čitljive – studentkinja ih objašnjava na odbrani
- zajednička ponašanja (učitavanje, prikaz odgovora, paginacija) su u zajedničkim komponentama,
  ne prepisana na svakoj stranici
