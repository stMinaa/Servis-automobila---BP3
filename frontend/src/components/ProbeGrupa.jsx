import { useState } from "react";
import { apiFetch } from "../api";
import PorukaBaze from "./PorukaBaze";
import Tabela from "./Tabela";

export default function ProbeGrupa({ probe, onOsvezi }) {
  const [sql, setSql] = useState("");
  const [ocekivano, setOcekivano] = useState("");
  const [aktivnaId, setAktivnaId] = useState(null);
  const [naredbe, setNaredbe] = useState([]);
  const [ucitavanje, setUcitavanje] = useState(false);

  async function izvrsi() {
    if (!sql.trim()) return;
    setUcitavanje(true);
    const res = await apiFetch("/api/sql", {
      method: "POST",
      body: JSON.stringify({ sql }),
    });
    setNaredbe(res.naredbe || []);
    setUcitavanje(false);
    if (onOsvezi) onOsvezi();
  }

  function klikProba(p) {
    setAktivnaId(p.id);
    setSql(p.sql);
    setOcekivano(p.ocekivano || "");
    setNaredbe([]);
  }

  return (
    <div className="probe-sekcija">
      <h3>Probe</h3>
      <div className="probe-dugmad">
        {probe.map(p => {
          const bazniTip = p.tip === "ok" ? "ok" : p.tip === "upozorenje" ? "upozorenje" : "greska";
          const aktivna = aktivnaId === p.id;
          return (
            <button
              key={p.id}
              className={`btn-proba btn-proba--${bazniTip}${aktivna ? " btn-proba--aktivna" : ""}`}
              onClick={() => klikProba(p)}
            >
              {p.tip === "ok" ? "✔" : p.tip === "upozorenje" ? "⚠" : "✘"} {p.naziv}
            </button>
          );
        })}
      </div>
      {ocekivano && (
        <div className="ocekivano-tekst">Očekivano: <em>{ocekivano}</em></div>
      )}
      <textarea
        className="sql-konzola-input"
        value={sql}
        onChange={e => setSql(e.target.value)}
        onKeyDown={e => { if (e.key === "Enter" && e.ctrlKey) { e.preventDefault(); izvrsi(); } }}
        rows={6}
        spellCheck={false}
        placeholder="SQL naredba (ili klikni probu iznad) · Ctrl+Enter = Izvrši"
      />
      <div className="btn-red">
        <button className="btn btn--primarno" onClick={izvrsi} disabled={ucitavanje}>
          {ucitavanje ? "Izvršava se…" : "Izvrši"}
        </button>
        {naredbe.length > 0 && (
          <button className="btn btn--sporedno" onClick={() => { setNaredbe([]); }}>
            Obriši rezultat
          </button>
        )}
      </div>
      {naredbe.map((n, i) => (
        <div key={i}>
          <PorukaBaze
            sql={n.sql}
            bind={{}}
            greska={n.greska}
            rezultat={
              n.greska ? null :
              n.kolone ? `${n.redova} red(ova) vraćeno` :
              `Uspešno – ${n.redova ?? 0} red(ova)`
            }
          />
          {!n.greska && n.kolone && (
            n.kolone.length === 1 && n.kolone[0].toUpperCase() === "PLAN_TABLE_OUTPUT"
              ? <pre className="plan-tekst">{n.redovi.map(r => r[0]).join("\n")}</pre>
              : <Tabela
                  kolone={n.kolone.map(k => ({ naziv: k, pk: false }))}
                  redovi={n.redovi}
                />
          )}
        </div>
      ))}
    </div>
  );
}
