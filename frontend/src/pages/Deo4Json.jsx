import { useEffect, useState } from "react";
import { apiFetch } from "../api";
import ProbeGrupa from "../components/ProbeGrupa";
import PorukaBaze from "../components/PorukaBaze";
import Tabela from "../components/Tabela";

export default function Deo4Json() {
  const [status, setStatus] = useState(null);
  const [probe, setProbe] = useState([]);
  const [gorivo, setGorivo] = useState("elektricni");
  const [hibridniRez, setHibridniRez] = useState(null);
  const [traziSe, setTraziSe] = useState(false);
  const [osveziBrojac, setOsveziBrojac] = useState(0);

  useEffect(() => {
    document.title = "Višemodelnost – JSON · Servis automobila";
    apiFetch("/api/deo4/json-status").then(setStatus);
    apiFetch("/api/probe/json").then(r => setProbe(r.probe || []));
  }, []);

  async function pokreniHibridni() {
    setTraziSe(true);
    const r = await apiFetch("/api/deo4/hibridni", {
      method: "POST",
      body: JSON.stringify({ gorivo }),
    });
    setHibridniRez(r);
    setTraziSe(false);
  }

  return (
    <div>
      <h1>Višemodelnost – JSON (tehnički podaci vozila)</h1>
      <p className="stranica-opis">
        Kolona <strong>Vozilo.TehnickiPodaci</strong> tipa <code>JSON</code> čuva
        tehničke podatke zavisno od vrste pogona. CHECK ograničenje{" "}
        <strong>CHK_VOZ_TEHNICKI_PODACI</strong> (IS JSON VALIDATE) proverava šemu:
        obavezna polja <code>gorivo</code> i <code>snagaKW</code>; dozvoljene
        vrednosti gorivo: benzin, dizel, hibrid, elektricni.
      </p>

      <h2>Objekti u bazi</h2>
      {status && (
        <table className="opt-objekti-tabela">
          <thead>
            <tr><th>Objekat</th><th>Tip</th><th>Detalj</th><th>Status</th></tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>{status.kolona?.naziv}</strong></td>
              <td><code>{status.kolona?.tip}</code></td>
              <td>tabela VOZILO</td>
              <td>–</td>
            </tr>
            <tr>
              <td><strong>{status.check?.naziv}</strong></td>
              <td>CHECK</td>
              <td>IS JSON VALIDATE</td>
              <td className={status.check?.status === "ENABLED" ? "status-ok" : "status-err"}>
                {status.check?.status}
              </td>
            </tr>
          </tbody>
        </table>
      )}

      {status?.check?.search_condition && (
        <>
          <h3 style={{ marginTop: 12, marginBottom: 4, fontSize: 13 }}>JSON šema (search_condition):</h3>
          <pre className="plan-tekst">{status.check.search_condition}</pre>
        </>
      )}

      <h2>Probe</h2>
      <ProbeGrupa probe={probe} onOsvezi={() => setOsveziBrojac(n => n + 1)} />

      <h2>Hibridni upit</h2>
      <p className="stranica-opis">
        JOIN RadniNalog ↔ Vozilo filtriran po <code>JSON_VALUE(TehnickiPodaci, '$.gorivo')</code>.
        Vraća naloge za električna vozila sa podacima o bateriji i dometu.
      </p>
      <div className="procedure-forma">
        <label>
          gorivo:
          <input
            type="text"
            value={gorivo}
            onChange={e => setGorivo(e.target.value)}
            onKeyDown={e => e.key === "Enter" && pokreniHibridni()}
            placeholder="elektricni / benzin / dizel / hibrid"
          />
        </label>
        <button className="btn btn--primarno" onClick={pokreniHibridni} disabled={traziSe}>
          {traziSe ? "Izvršava se…" : "Pokreni"}
        </button>
      </div>
      {hibridniRez && (
        <>
          <PorukaBaze
            sql={hibridniRez.sql}
            bind={hibridniRez.bind}
            rezultat={hibridniRez.greska ? null : `${hibridniRez.redova ?? 0} redova`}
            greska={hibridniRez.greska}
          />
          {!hibridniRez.greska && hibridniRez.kolone && (
            <Tabela
              kolone={hibridniRez.kolone.map(k => ({ naziv: k, pk: false }))}
              redovi={hibridniRez.redovi || []}
            />
          )}
        </>
      )}
    </div>
  );
}
