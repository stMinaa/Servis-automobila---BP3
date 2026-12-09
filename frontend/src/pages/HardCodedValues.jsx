import { useEffect, useState } from "react";
import { apiFetch } from "../api";
import ProbeGrupa from "../components/ProbeGrupa";
import PorukaBaze from "../components/PorukaBaze";
import Tabela from "../components/Tabela";

function PregledTabele({ ime, osveziBrojac }) {
  const [data, setData] = useState(null);
  useEffect(() => {
    apiFetch(`/api/tabela/${ime}?stranica=1`).then(setData);
  }, [ime, osveziBrojac]);
  if (!data) return null;
  return (
    <div className="pregled-tabela-sekcija">
      <h4>{ime}</h4>
      <Tabela kolone={data.kolone || []} redovi={data.redovi || []} />
    </div>
  );
}

export default function HardCodedValues() {
  const [chk, setChk] = useState(null);
  const [vrednosti, setVrednosti] = useState("");
  const [procRes, setProcRes] = useState(null);
  const [osveziBrojac, setOsveziBrojac] = useState(0);
  const [probe, setProbe] = useState([]);

  useEffect(() => {
    document.title = "Hard-Coded Values · Servis automobila";
    apiFetch("/api/probe/hcv").then(r => setProbe(r.probe || []));
  }, []);

  useEffect(() => {
    apiFetch("/api/opt/chk-treb-rj").then(setChk);
  }, [osveziBrojac]);

  async function pozoviproceduru() {
    if (!vrednosti.trim()) return;
    const r = await apiFetch("/api/opt/p-izmeni-sifre-rj", {
      method: "POST",
      body: JSON.stringify({ vrednosti }),
    });
    setProcRes(r);
    setOsveziBrojac(n => n + 1);
  }

  function osvezi() { setOsveziBrojac(n => n + 1); }

  return (
    <div>
      <h1>4.4 Hard-Coded Values – RadnaJedinica</h1>
      <p className="stranica-opis">
        Tabela <strong>RadnaJedinica</strong> je obrisana. Dozvoljene vrednosti kolone
        <strong> Trebovanje.RadnaJedinica</strong> čuvaju se direktno u CHECK ograničenju
        <strong> CHK_TREB_RJ</strong>. Procedura <strong>p_izmeni_sifre_rj</strong>
        menja skup dozvoljenih vrednosti (DDL → implicitni COMMIT).
      </p>

      <h2>Objekti u bazi</h2>
      {chk && (
        <table className="opt-objekti-tabela">
          <thead>
            <tr><th>Objekat</th><th>Detalj</th><th>Status</th></tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>CHK_TREB_RJ</strong></td>
              <td className="celija-monofont">
                {chk.search_condition || "–"}
              </td>
              <td className={chk.status === "ENABLED" ? "status-ok" : "status-err"}>
                {chk.status}
              </td>
            </tr>
            <tr>
              <td><strong>p_izmeni_sifre_rj</strong></td>
              <td>procedura</td>
              <td className={chk.procedura_status === "VALID" ? "status-ok" : "status-err"}>
                {chk.procedura_status}
              </td>
            </tr>
          </tbody>
        </table>
      )}

      <h2>Poziv procedure p_izmeni_sifre_rj</h2>
      <div className="upozorenje-ddl">
        ⚠ Procedura izvršava DDL (ALTER TABLE) → <strong>implicitni COMMIT</strong>.
        Sve nepotvrđene izmene pre poziva postaju trajne.
      </div>
      <label htmlFor="proc-vrednosti" className="label-iznad">
        Vrednosti (odvojene ; )
      </label>
      <div className="procedure-forma">
        <input
          id="proc-vrednosti"
          type="text"
          value={vrednosti}
          onChange={e => setVrednosti(e.target.value)}
          placeholder="0311 - RJ Servis Peugeot;0312 - RJ Servis Opel;..."
        />
        <button className="btn btn--primarno" onClick={pozoviproceduru}>
          Pozovi proceduru
        </button>
      </div>
      {procRes && (
        <>
          <PorukaBaze
            sql={procRes.sql}
            bind={procRes.bind}
            greska={procRes.greska}
            rezultat={procRes.greska ? null : "Procedura izvršena"}
          />
          {procRes.search_condition && (
            <div>
              <strong>Novo CHK_TREB_RJ:</strong>
              <div className="search-condition-box">{procRes.search_condition}</div>
            </div>
          )}
        </>
      )}

      <PregledTabele ime="TREBOVANJE" osveziBrojac={osveziBrojac} />

      <ProbeGrupa probe={probe} onOsvezi={osvezi} />
    </div>
  );
}
