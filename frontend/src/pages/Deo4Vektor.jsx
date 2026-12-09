import { useEffect, useState } from "react";
import { apiFetch } from "../api";
import ProbeGrupa from "../components/ProbeGrupa";
import PorukaBaze from "../components/PorukaBaze";
import Tabela from "../components/Tabela";
import Forma from "../components/Forma";

// Mala CRUD tabela za ručne naloge 1001-1007
function NaloziTabela({ osveziBrojac, onRezultat }) {
  const [podaci, setPodaci] = useState(null);
  const [forma, setForma] = useState(null); // null | "insert" | {originalRed}

  async function ucitaj() {
    const data = await apiFetch("/api/deo4/vec-nalozi");
    setPodaci(data);
  }

  useEffect(() => { ucitaj(); }, [osveziBrojac]);

  async function sacuvajInsert(form) {
    const popunjeni = Object.fromEntries(Object.entries(form).filter(([, v]) => v !== ""));
    const data = await apiFetch("/api/tabela/RADNINALOG", {
      method: "POST",
      body: JSON.stringify(popunjeni),
    });
    if (onRezultat) onRezultat(data);
    if (!data.greska) { setForma(null); ucitaj(); }
  }

  async function sacuvajUpdate(form, originalRed) {
    if (!podaci) return;
    const pk = {};
    podaci.kolone.filter(k => k.pk).forEach(k => {
      const idx = podaci.kolone.indexOf(k);
      pk[k.naziv] = originalRed[idx];
    });
    const izmene = {};
    podaci.kolone.forEach((k, i) => {
      const origStr = originalRed[i] === null ? "" : String(originalRed[i]);
      if (form[k.naziv] !== origStr) izmene[k.naziv] = form[k.naziv];
    });
    if (!Object.keys(izmene).length) {
      if (onRezultat) onRezultat({ greska: "Nije promenjena nijedna vrednost.", sql: "", bind: {} });
      return;
    }
    const data = await apiFetch("/api/tabela/RADNINALOG", {
      method: "PUT",
      body: JSON.stringify({ pk, izmene }),
    });
    if (onRezultat) onRezultat(data);
    if (!data.greska) { setForma(null); ucitaj(); }
  }

  async function obrisi(red) {
    if (!podaci) return;
    const pk = {};
    podaci.kolone.filter(k => k.pk).forEach(k => {
      const idx = podaci.kolone.indexOf(k);
      pk[k.naziv] = red[idx];
    });
    const data = await apiFetch("/api/tabela/RADNINALOG", {
      method: "DELETE",
      body: JSON.stringify({ pk }),
    });
    if (onRezultat) onRezultat(data);
    if (!data.greska) ucitaj();
  }

  function redKaoObj(red) {
    if (!podaci) return {};
    return Object.fromEntries(
      podaci.kolone.map((k, i) => [k.naziv, red[i] === null ? "" : String(red[i])])
    );
  }

  if (!podaci) return <div className="text-muted">Učitava se…</div>;
  if (podaci.greska) return <div className="greska-inline">{podaci.greska}</div>;

  return (
    <div>
      <div className="btn-red" style={{ marginBottom: 8 }}>
        <button className="btn btn--primarno" onClick={() => setForma("insert")}>
          + Novi unos
        </button>
      </div>

      {forma === "insert" && (
        <Forma
          naslov="Novi nalog"
          tip="insert"
          kolone={podaci.kolone}
          vrednosti={{}}
          onSubmit={sacuvajInsert}
          onOtkazi={() => setForma(null)}
        />
      )}

      {forma && forma !== "insert" && (
        <Forma
          naslov="Izmeni nalog"
          tip="update"
          kolone={podaci.kolone}
          vrednosti={redKaoObj(forma.originalRed)}
          onSubmit={form => sacuvajUpdate(form, forma.originalRed)}
          onOtkazi={() => setForma(null)}
        />
      )}

      <div className="tabela-okvir">
        <table>
          <thead>
            <tr>
              {podaci.kolone.map(k => (
                <th key={k.naziv}>
                  {k.naziv}
                  {k.pk && <span className="oznaka oznaka--pk">PK</span>}
                </th>
              ))}
              <th></th>
            </tr>
          </thead>
          <tbody>
            {podaci.redovi.length === 0 && (
              <tr><td colSpan={podaci.kolone.length + 1} className="null-vrednost">Nema redova</td></tr>
            )}
            {podaci.redovi.map((red, ri) => (
              <tr key={ri}>
                {red.map((val, ci) => (
                  <td key={ci} className={val === null ? "" : ""}>
                    {val === null ? <em className="null-vrednost">null</em> : String(val)}
                  </td>
                ))}
                <td style={{ whiteSpace: "nowrap" }}>
                  <button className="btn btn--sporedno"
                    style={{ padding: "2px 8px", fontSize: 12, marginRight: 4 }}
                    onClick={() => setForma({ originalRed: red })}>Izmeni</button>
                  <button className="btn btn--opasno"
                    style={{ padding: "2px 8px", fontSize: 12 }}
                    onClick={() => obrisi(red)}>Obriši</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default function Deo4Vektor() {
  const [vecStatus, setVecStatus] = useState(null);
  const [probe, setProbe] = useState([]);
  const [tekst, setTekst] = useState("");
  const [pretragaRez, setPretragaRez] = useState(null);
  const [traziSe, setTraziSe] = useState(false);
  const [crudRez, setCrudRez] = useState(null);
  const [osveziBrojac, setOsveziBrojac] = useState(0);

  useEffect(() => {
    document.title = "Vektorska pretraga · Servis automobila";
    apiFetch("/api/deo4/vec-status").then(setVecStatus);
    apiFetch("/api/probe/vektor").then(r => setProbe(r.probe || []));
  }, []);

  async function trazi() {
    if (!tekst.trim()) return;
    setTraziSe(true);
    const r = await apiFetch("/api/deo4/pretraga", {
      method: "POST",
      body: JSON.stringify({ tekst }),
    });
    setPretragaRez(r);
    setTraziSe(false);
  }

  function osvezi() { setOsveziBrojac(n => n + 1); }

  return (
    <div>
      <h1>Nova mogućnost SUBP-a – vektorska pretraga</h1>
      <p className="stranica-opis">
        Kolona <strong>RadniNalog.Embedding</strong> (<code>VECTOR(384, FLOAT32)</code>) čuva
        vektorsku reprezentaciju opisa kvara. Vektorski indeks <strong>RN_EMBEDDING_IDX</strong>{" "}
        (HNSW, COSINE) ubrzava pretragu najbližih vektora. Vektor iz teksta pravi aplikacija
        (Python, model intfloat/multilingual-e5-small), jer učitavanje ONNX modela u bazu nije
        podržano (ORA-40216); čuvanje, indeks i pretragu radi baza.
      </p>

      <h2>Objekti u bazi</h2>
      {vecStatus && (
        <table className="opt-objekti-tabela">
          <thead>
            <tr><th>Tip</th><th>Naziv</th><th>Detalj</th><th>Status</th></tr>
          </thead>
          <tbody>
            <tr>
              <td>KOLONA</td>
              <td><strong>RadniNalog.{vecStatus.embedding_kolona?.naziv}</strong></td>
              <td><code>VECTOR(384, FLOAT32)</code></td>
              <td>–</td>
            </tr>
            <tr>
              <td>INDEKS</td>
              <td><strong>{vecStatus.indeks?.naziv}</strong></td>
              <td>{vecStatus.indeks?.tip} · COSINE</td>
              <td className={vecStatus.indeks?.status === "VALID" ? "status-ok" : "status-err"}>
                {vecStatus.indeks?.status}
              </td>
            </tr>
            <tr>
              <td>TRIGER</td>
              <td><strong>{vecStatus.triger?.naziv}</strong></td>
              <td>{vecStatus.triger?.tip} {vecStatus.triger?.dogadjaj}</td>
              <td className={vecStatus.triger?.status === "ENABLED" ? "status-ok" : "status-err"}>
                {vecStatus.triger?.status}
              </td>
            </tr>
          </tbody>
        </table>
      )}

      <h2>Podaci – ručni nalozi (1001–1007)</h2>
      <p className="stranica-opis">
        CRUD sa automatskim ažuriranjem Embedding-a: pri INSERT/UPDATE koji menja{" "}
        <code>OpisNeispravnosti</code>, aplikacija odmah pozove{" "}
        <code>UPDATE … SET Embedding = :v</code> kao drugu naredbu.
      </p>
      {crudRez && (
        <>
          <PorukaBaze
            sql={crudRez.sql}
            bind={crudRez.bind}
            rezultat={crudRez.greska ? null : `${crudRez.redova ?? 1} red`}
            greska={crudRez.greska}
          />
          {!crudRez.greska && crudRez.sql2 && (
            <PorukaBaze
              sql={crudRez.sql2}
              bind={crudRez.bind2}
              rezultat={crudRez.greska2 ? null : "Embedding ažuriran"}
              greska={crudRez.greska2}
            />
          )}
          {!crudRez.greska && crudRez.red && (
            <>
              <div className="text-muted" style={{ fontSize: 12, margin: "4px 0" }}>Re-pročitani red:</div>
              {crudRez.kolone_prikaz && (
                <Tabela kolone={crudRez.kolone_prikaz} redovi={[crudRez.red]} />
              )}
            </>
          )}
        </>
      )}
      <NaloziTabela
        osveziBrojac={osveziBrojac}
        onRezultat={data => { setCrudRez(data); if (!data.greska) osvezi(); }}
      />

      <h2>Pretraga sličnih kvarova</h2>
      <p className="stranica-opis">
        Tekst se pretvara u vektor (Python model), pa se traži 10 najbližih vektora u bazi
        (FETCH APPROX WITH TARGET ACCURACY 90).
      </p>
      <div className="procedure-forma">
        <input
          type="text"
          value={tekst}
          onChange={e => setTekst(e.target.value)}
          onKeyDown={e => e.key === "Enter" && trazi()}
          placeholder="npr. Buka iz motora"
        />
        <button className="btn btn--primarno" onClick={trazi} disabled={traziSe}>
          {traziSe ? "Traži se…" : "Traži"}
        </button>
      </div>
      {pretragaRez && (
        <>
          <PorukaBaze
            sql={pretragaRez.sql}
            bind={pretragaRez.bind}
            rezultat={pretragaRez.greska ? null : `${pretragaRez.redova ?? 0} rezultata`}
            greska={pretragaRez.greska}
          />
          {!pretragaRez.greska && pretragaRez.kolone && (
            <Tabela
              kolone={pretragaRez.kolone.map(k => ({ naziv: k, pk: false }))}
              redovi={pretragaRez.redovi || []}
            />
          )}
        </>
      )}

      <h2>Probe</h2>
      <ProbeGrupa probe={probe} onOsvezi={osvezi} />
    </div>
  );
}
