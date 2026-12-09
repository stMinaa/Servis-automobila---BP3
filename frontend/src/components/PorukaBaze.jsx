import { useState } from "react";

export default function PorukaBaze({ sql, bind, rezultat, greska }) {
  const [kopiran, setKopiran] = useState(false);

  if (!sql && !greska) return null;

  const jeMreza = greska?.startsWith("MREZA:");
  if (jeMreza) {
    return (
      <div className="panel-odgovor panel-odgovor--mreza" role="alert" aria-live="assertive">
        <div className="panel-odgovor__rezultat">
          ⚠ {greska.substring(6)}
        </div>
      </div>
    );
  }

  const bindRedovi = bind ? Object.entries(bind) : [];
  const prvaLinija = greska ? greska.split("\n")[0] : null;
  const ostaleLinije = greska ? greska.split("\n").slice(1).join("\n") : null;

  function kopirajSql() {
    navigator.clipboard.writeText(sql).then(() => {
      setKopiran(true);
      setTimeout(() => setKopiran(false), 1500);
    });
  }

  return (
    <div
      className={`panel-odgovor ${greska ? "panel-odgovor--greska" : "panel-odgovor--uspeh"}`}
      role={greska ? "alert" : undefined}
      aria-live="polite"
    >
      <div className="panel-odgovor__zaglavlje">
        {sql && <div className="panel-odgovor__sql">{sql}</div>}
        {sql && (
          <button className="btn-kopiraj" onClick={kopirajSql} title="Kopiraj SQL u clipboard">
            {kopiran ? "✓ Kopirano" : "Kopiraj SQL"}
          </button>
        )}
      </div>
      {bindRedovi.length > 0 && (
        <div className="panel-odgovor__bind">
          {bindRedovi.map(([k, v]) => (
            <span key={k}>:{k} = {JSON.stringify(v)}{"  "}</span>
          ))}
        </div>
      )}
      <div className="panel-odgovor__rezultat">
        {greska ? (
          <>
            <span className="ora-kod">{prvaLinija}</span>
            {ostaleLinije && <pre>{ostaleLinije}</pre>}
          </>
        ) : (
          <span>{rezultat}</span>
        )}
      </div>
    </div>
  );
}
