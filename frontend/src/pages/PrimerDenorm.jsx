import { useState, useEffect, useRef } from "react";
import { useParams } from "react-router-dom";
import { apiFetch } from "../api";
import PorukaBaze from "../components/PorukaBaze";
import Tabela from "../components/Tabela";
import Forma from "../components/Forma";

function prikaziRezultat(r) {
  if (r.greska) return null;
  if (r.kolone) return `${r.redova} red(ova) vraćeno`;
  return `Uspešno – ${r.redova ?? 0} red(ova)`;
}

// ── 1 · Tabela trigera ────────────────────────────────────────────────────────

function kratakOpis(opis) {
  if (!opis) return "";
  const idx = opis.indexOf(";");
  const s = idx > 0 ? opis.substring(0, idx) : opis;
  return s.length > 70 ? s.substring(0, 70) + "…" : s;
}

function TabelaTrigera({ trigeri, aktivan, onKlik }) {
  if (!trigeri || trigeri.length === 0) return null;
  return (
    <div className="tabela-okvir">
      <table>
        <thead>
          <tr>
            <th>Tabela</th>
            <th>Tip trigera</th>
            <th>Kolona</th>
            <th>Pot.</th>
            <th>Šta radi</th>
            <th>Triger</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {trigeri.map((t, i) => {
            const ne = !t.potreban;
            const aktv = aktivan === t.naziv && t.naziv;
            return (
              <tr
                key={i}
                className={[
                  "triger-red",
                  ne ? "triger-red--ne" : "",
                  aktv ? "triger-red--aktivan" : "",
                  t.naziv ? "triger-red--klikabilno" : "",
                ].filter(Boolean).join(" ")}
                onClick={() => t.naziv && onKlik(t.naziv === aktivan ? null : t.naziv)}
                title={t.opis}
              >
                <td><code className="monofont">{t.tabela}</code></td>
                <td><span className="tip-trigera">{t.tip}</span></td>
                <td>
                  {t.kolona
                    ? t.kolona.split(" · ").map((k, ki) => (
                        <span key={ki}>
                          {ki > 0 && <span className="text-muted"> · </span>}
                          <code className="kol-oznaka">{k}</code>
                        </span>
                      ))
                    : null}
                </td>
                <td>
                  {ne
                    ? <span className="ne-oznaka">NE</span>
                    : <span className="da-oznaka">DA</span>}
                </td>
                <td className="sta-radi-tekst">{kratakOpis(t.opis)}</td>
                <td>
                  {t.naziv
                    ? <code className="monofont triger-naziv">{t.naziv}</code>
                    : <span className="razlog-tekst">{t.razlog}</span>}
                </td>
                <td>
                  {t.naziv && t.status && (
                    <span className={`status-oznaka status-oznaka--${t.status?.toLowerCase()}`}>
                      {t.status}
                    </span>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

// ── Mini CRUD tabela u sekciji 2 ──────────────────────────────────────────────

function MiniTabela({ primerId, tabCfg, onRezultat }) {
  const [podaci, setPodaci] = useState(null);
  const [filterVal, setFilterVal] = useState("");
  const [stranica, setStranica] = useState(1);
  const [crudForm, setCrudForm] = useState(null); // null | { tip, red }
  const [crudRezultat, setCrudRezultat] = useState(null);

  async function ucitaj(fv, str) {
    const qp = fv !== undefined ? fv : filterVal;
    const st = str !== undefined ? str : stranica;
    const res = await apiFetch(
      `/api/primeri/${primerId}/tabela/${tabCfg.ime}?filter_val=${encodeURIComponent(qp)}&stranica=${st}`
    );
    setPodaci(res);
  }

  useEffect(() => { setStranica(1); ucitaj("", 1); }, [primerId, tabCfg.ime]);

  async function izvrsiCrud(form) {
    const ime = tabCfg.ime;
    let res;
    if (crudForm.tip === "insert") {
      const popunjeni = Object.fromEntries(Object.entries(form).filter(([, v]) => v !== ""));
      res = await apiFetch(`/api/tabela/${ime}`, {
        method: "POST",
        body: JSON.stringify(popunjeni),
      });
    } else if (crudForm.tip === "update") {
      const pk = pkIzReda(crudForm.redRaw);
      const izmene = {};
      kolone.forEach((k, i) => {
        const origStr = crudForm.redRaw[i] === null ? "" : String(crudForm.redRaw[i]);
        if (form[k.naziv] !== origStr) izmene[k.naziv] = form[k.naziv];
      });
      res = await apiFetch(`/api/tabela/${ime}`, {
        method: "PUT",
        body: JSON.stringify({ pk, izmene }),
      });
    }
    setCrudRezultat(res);
    if (!res?.greska) { setCrudForm(null); ucitaj(filterVal, stranica); }
    if (onRezultat) onRezultat(res);
  }

  async function obrisi(pk) {
    const res = await apiFetch(`/api/tabela/${tabCfg.ime}`, {
      method: "DELETE",
      body: JSON.stringify({ pk }),
    });
    setCrudRezultat(res);
    if (!res?.greska) ucitaj(filterVal, stranica);
    if (onRezultat) onRezultat(res);
  }

  if (!podaci) return <div className="text-muted" style={{ padding: 8 }}>Učitavanje…</div>;
  if (podaci.greska) return <div className="greska-inline">{podaci.greska}</div>;

  const kolone = podaci.kolone || [];
  const redovi = podaci.redovi || [];

  // Prikaz: samo PK i kopija kolone (bez horizontalnog skrola)
  // Forma: sve kolone
  const kolonePrikaz = kolone.filter(k => k.pk || k.kopija);
  const indeksiPrikaz = kolonePrikaz.map(k => kolone.indexOf(k));

  function pkIzReda(redRaw) {
    return Object.fromEntries(
      kolone.filter(k => k.pk).map(k => {
        const idx = kolone.indexOf(k);
        return [k.naziv, redRaw[idx]];
      })
    );
  }

  function strObjekat(redRaw) {
    return Object.fromEntries(
      kolone.map((k, i) => [k.naziv, redRaw[i] === null ? "" : String(redRaw[i])])
    );
  }

  return (
    <div className="mini-tabela">
      <div className="mini-tabela-header">
        <span className={`uloga-label uloga-label--${tabCfg.uloga}`}>
          {tabCfg.uloga?.toUpperCase()}
        </span>
        <code className="monofont tabela-ime-label">{tabCfg.ime}</code>
        {tabCfg.filter_kol && (
          <label className="filter-inline">
            <span className="text-muted">Filter {tabCfg.filter_kol}:</span>
            <input
              type="text"
              className="filter-input"
              value={filterVal}
              placeholder={
                tabCfg.filter_min != null
                  ? `${tabCfg.filter_min}–${tabCfg.filter_max}`
                  : "sve"
              }
              onChange={e => { setFilterVal(e.target.value); setStranica(1); ucitaj(e.target.value, 1); }}
            />
          </label>
        )}
      </div>

      <div className="tabela-okvir">
        <table>
          <thead>
            <tr>
              {kolonePrikaz.map(k => (
                <th key={k.naziv} className={k.kopija ? "th-kopija" : ""}>
                  {k.naziv}
                  {k.pk && <span className="pk-chip">PK</span>}
                </th>
              ))}
              <th></th>
            </tr>
          </thead>
          <tbody>
            {redovi.map((redRaw, ri) => (
              <tr key={ri}>
                {kolonePrikaz.map((k, ki) => (
                  <td key={ki} className={k.kopija ? "td-kopija" : ""}>
                    {redRaw[indeksiPrikaz[ki]] === null || redRaw[indeksiPrikaz[ki]] === undefined
                      ? <em className="null-vrednost">null</em>
                      : String(redRaw[indeksiPrikaz[ki]])}
                  </td>
                ))}
                <td className="crud-akcije">
                  <button
                    className="btn-mini btn-mini--edit"
                    onClick={() => setCrudForm({ tip: "update", redRaw })}
                  >Izmeni</button>
                  <button
                    className="btn-mini btn-mini--del"
                    onClick={() => obrisi(pkIzReda(redRaw))}
                  >Obriši</button>
                </td>
              </tr>
            ))}
            {redovi.length === 0 && (
              <tr><td colSpan={kolonePrikaz.length + 1} className="prazna-tabela">Nema podataka</td></tr>
            )}
          </tbody>
        </table>
      </div>

      {podaci.ukupno > podaci.po_strani && (
        <div className="mini-paginacija">
          <button
            className="btn-mini"
            disabled={stranica <= 1}
            onClick={() => { const s = stranica - 1; setStranica(s); ucitaj(filterVal, s); }}
          >←</button>
          <span className="text-muted" style={{ fontSize: 11 }}>
            {stranica} / {Math.ceil(podaci.ukupno / podaci.po_strani)}
            &nbsp;({podaci.ukupno} red.)
          </span>
          <button
            className="btn-mini"
            disabled={stranica >= Math.ceil(podaci.ukupno / podaci.po_strani)}
            onClick={() => { const s = stranica + 1; setStranica(s); ucitaj(filterVal, s); }}
          >→</button>
        </div>
      )}

      <div className="mini-crud-dugmad">
        <button
          className="btn btn--sporedno"
          onClick={() => setCrudForm({ tip: "insert", redRaw: null })}
        >
          + Dodaj
        </button>
      </div>

      {crudForm && (
        <div className="crud-forma-okvir">
          <Forma
            naslov={crudForm.tip === "insert" ? `Dodaj – ${tabCfg.ime}` : `Izmeni – ${tabCfg.ime}`}
            tip={crudForm.tip}
            kolone={kolone}
            vrednosti={crudForm.tip === "update" ? strObjekat(crudForm.redRaw) : {}}
            onSubmit={izvrsiCrud}
            onOtkazi={() => { setCrudForm(null); setCrudRezultat(null); }}
          />
        </div>
      )}

      {crudRezultat && (
        <PorukaBaze
          sql={crudRezultat.sql}
          bind={crudRezultat.bind}
          rezultat={crudRezultat.greska ? null : `Uspešno – ${crudRezultat.redova ?? 1} red(ova)`}
          greska={crudRezultat.greska}
        />
      )}
    </div>
  );
}

// ── Probovi – dugmad ✔/✘ + SQL polje ─────────────────────────────────────────

function ProbeTrigera({ probe, aktivniTriger, aktivnaProba, onProba }) {
  if (!probe || probe.length === 0) return null;

  const vidljive = aktivniTriger
    ? probe.filter(p => p.triger === aktivniTriger || p.triger === null)
    : probe;

  return (
    <div className="probe-lista">
      {vidljive.map(p => {
        const istaknuta = p.id === aktivnaProba;
        return (
          <div key={p.id} className={`probe-red ${istaknuta ? "probe-red--aktivna" : ""}`}>
            <button
              className={`probe-btn probe-btn--${p.tip}`}
              onClick={() => onProba(p)}
              title={p.naziv}
            >
              {p.tip === "ok" ? "✔" : "✘"}
            </button>
            <span className="probe-naziv">{p.naziv}</span>
          </div>
        );
      })}
    </div>
  );
}

// ── Prikaz rezultata (/api/sql vraca naredbe[]) ───────────────────────────────

function OdgovorBaze({ rezultati }) {
  if (!rezultati || rezultati.length === 0) return null;
  return (
    <div className="odgovor-lista">
      {rezultati.map((r, i) => (
        <div key={i}>
          <PorukaBaze
            sql={r.sql}
            bind={{}}
            greska={r.greska}
            rezultat={prikaziRezultat(r)}
          />
          {!r.greska && r.kolone && (
            r.kolone.length === 1 && r.kolone[0].toUpperCase() === "PLAN_TABLE_OUTPUT"
              ? <pre className="plan-tekst">{r.redovi.map(row => row[0]).join("\n")}</pre>
              : <Tabela
                  kolone={r.kolone.map(k => ({ naziv: k, pk: false }))}
                  redovi={r.redovi || []}
                />
          )}
        </div>
      ))}
    </div>
  );
}

// ── Glavna komponenta ─────────────────────────────────────────────────────────

export default function PrimerDenorm() {
  const { id } = useParams();
  const [primer, setPrimer] = useState(null);
  const [ucitavanje, setUcitavanje] = useState(true);
  const [greska, setGreska] = useState(null);

  const [aktivniTriger, setAktivniTriger] = useState(null);
  const [aktivnaProba, setAktivnaProba] = useState(null);
  const [sqlPolje, setSqlPolje] = useState("");
  const [ocekivano, setOcekivano] = useState("");
  const [rezultati, setRezultati] = useState([]);
  const [izvrsavanje, setIzvrsavanje] = useState(false);

  // ref za mini-tabele da bi se osvežile posle izvrsavanja SQL-a
  const tabelaRefovi = useRef({});

  useEffect(() => {
    setUcitavanje(true);
    setGreska(null);
    setPrimer(null);
    setAktivniTriger(null);
    setAktivnaProba(null);
    setSqlPolje("");
    setOcekivano("");
    setRezultati([]);
    apiFetch(`/api/primeri/${id}`).then(data => {
      if (data.greska) setGreska(data.greska);
      else {
        setPrimer(data);
        document.title = `${data.naslov} · Servis automobila`;
      }
      setUcitavanje(false);
    });
  }, [id]);

  function klikProba(p) {
    setAktivnaProba(p.id);
    setSqlPolje(p.sql);
    setOcekivano(p.ocekivano || "");
  }

  async function izvrsi() {
    if (!sqlPolje.trim()) return;
    setIzvrsavanje(true);
    const res = await apiFetch("/api/sql", {
      method: "POST",
      body: JSON.stringify({ sql: sqlPolje }),
    });
    setRezultati(res.naredbe || []);
    setIzvrsavanje(false);
    // osvezi tabele
    Object.values(tabelaRefovi.current).forEach(fn => fn && fn());
  }

  if (ucitavanje) return <div className="text-muted" style={{ padding: 24 }}>Učitavanje…</div>;
  if (greska) return <div className="greska-inline" style={{ padding: 24 }}>{greska}</div>;
  if (!primer) return null;

  const tabele = primer.tabele || [];
  const perRed = primer.tabele_per_red || 2;

  // Razbij tabele u redove
  const tabelaRedi = [];
  for (let i = 0; i < tabele.length; i += perRed) {
    tabelaRedi.push(tabele.slice(i, i + perRed));
  }

  return (
    <div className="primer-denorm">
      {/* ── Zaglavlje ── */}
      <h1>{primer.naslov}</h1>
      <p className="stranica-opis">{primer.opis}</p>

      {/* ── Sekcija 1: Tabela trigera ── */}
      <div className="sekcija-okvir">
        <div className="sekcija-naslov">1 · Tabela trigera</div>
        {primer.ostali_trigeri && primer.ostali_trigeri.length > 0 && (
          <div className="ostali-trigeri-hint text-muted">
            Ostali trigeri nad ovim tabelama:{" "}
            {primer.ostali_trigeri.map((t, i) => (
              <span key={i}>
                {i > 0 && ", "}
                <code className="monofont">{t}</code>
              </span>
            ))}
          </div>
        )}
        <TabelaTrigera
          trigeri={primer.trigeri}
          aktivan={aktivniTriger}
          onKlik={setAktivniTriger}
        />
        {aktivniTriger && (
          <div className="aktivan-hint text-muted" style={{ padding: "4px 12px 8px" }}>
            Prikazuju se probe za triger{" "}
            <code className="monofont">{aktivniTriger}</code>
            {" "}<button
              className="btn-link"
              onClick={() => setAktivniTriger(null)}
            >× pokaži sve</button>
          </div>
        )}
      </div>

      {/* ── Sekcija 2: Izvor i kopija ── */}
      <div className="sekcija-okvir">
        <div className="sekcija-naslov">2 · Izvor i kopija</div>
        {tabelaRedi.map((red, ri) => (
          <div key={ri} className="tabela-red-layout">
            {red.map(tabCfg => (
              <MiniTabela
                key={tabCfg.ime}
                primerId={id}
                tabCfg={tabCfg}
                onRezultat={res => {
                  if (res) setRezultati([res]);
                }}
              />
            ))}
          </div>
        ))}
      </div>

      {/* ── Sekcija 3: Probe + SQL polje ── */}
      <div className="sekcija-okvir">
        <div className="sekcija-naslov">3 · Probe trigera</div>

        <ProbeTrigera
          probe={primer.probe}
          aktivniTriger={aktivniTriger}
          aktivnaProba={aktivnaProba}
          onProba={klikProba}
        />

        <div className="sql-polje-okvir">
          <textarea
            className="sql-polje"
            value={sqlPolje}
            onChange={e => setSqlPolje(e.target.value)}
            rows={6}
            placeholder="-- SQL naredba (može više, razdvojenih tačka-zarezom)"
            spellCheck={false}
          />
          <div className="sql-polje-dno">
            <span className="ocekivano-tekst">
              {ocekivano && <>Očekivano: <span>{ocekivano}</span></>}
            </span>
            <button
              className="btn btn--primarno"
              onClick={izvrsi}
              disabled={izvrsavanje || !sqlPolje.trim()}
            >
              {izvrsavanje ? "Izvršava se…" : "Izvrši"}
            </button>
          </div>
        </div>
      </div>

      {/* ── Sekcija 4: Odgovor baze ── */}
      {rezultati.length > 0 && (
        <div className="sekcija-okvir sekcija-okvir--odgovor">
          <div className="sekcija-naslov">Odgovor baze</div>
          <OdgovorBaze rezultati={rezultati} />
        </div>
      )}
    </div>
  );
}
