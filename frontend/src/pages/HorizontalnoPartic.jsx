import { useEffect, useState } from "react";
import { apiFetch } from "../api";
import ProbeGrupa from "../components/ProbeGrupa";
import PorukaBaze from "../components/PorukaBaze";

export default function HorizontalnoPartic() {
  const [particije, setParticije] = useState([]);
  const [statsMsg, setStatsMsg] = useState(null);
  const [osveziBrojac, setOsveziBrojac] = useState(0);
  const [probe, setProbe] = useState([]);

  function ucitajParticije() {
    apiFetch("/api/opt/particije").then(r => setParticije(r.particije || []));
  }

  useEffect(() => {
    document.title = "Horizontalno particionisanje · Servis automobila";
    apiFetch("/api/probe/horizontalno").then(r => setProbe(r.probe || []));
  }, []);

  useEffect(() => { ucitajParticije(); }, [osveziBrojac]);

  async function gatherStats() {
    setStatsMsg(null);
    const r = await apiFetch("/api/opt/stats", { method: "POST", body: "{}" });
    setStatsMsg(r);
    ucitajParticije();
  }

  return (
    <div>
      <h1>4.2 Horizontalno particionisanje</h1>
      <p className="stranica-opis">
        Tabela <strong>Racun</strong> je particionisana RANGE/INTERVAL po koloni
        <strong> DatumIzdavanja</strong> (jedna particija po godini).
        Upiti sa uslovom po datumu čitaju samo relevantnu particiju (partition pruning).
      </p>

      <h2>Particije tabele RACUN</h2>
      <div className="btn-red" style={{ marginBottom: 8 }}>
        <button className="btn btn--sporedno" onClick={gatherStats}>
          Gather Table Stats
        </button>
        <span className="text-muted" style={{ fontSize: 12 }}>
          &nbsp;(ažurira NUM_ROWS)
        </span>
      </div>
      {statsMsg && (
        <PorukaBaze
          sql={statsMsg.sql}
          bind={{}}
          greska={statsMsg.greska}
          rezultat={statsMsg.greska ? null : "Statistika prikupljena"}
        />
      )}
      <table className="opt-objekti-tabela">
        <thead>
          <tr><th>Particija</th><th>Granica (VALUES LESS THAN)</th><th>Num Rows</th></tr>
        </thead>
        <tbody>
          {particije.map(p => (
            <tr key={p.naziv}>
              <td><strong>{p.naziv}</strong></td>
              <td style={{ fontFamily: "monospace", fontSize: 12 }}>{p.high_value}</td>
              <td>{p.num_rows ?? "–"}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <ProbeGrupa
        probe={probe}
        onOsvezi={() => setOsveziBrojac(n => n + 1)}
      />
    </div>
  );
}
