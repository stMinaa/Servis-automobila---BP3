import { useState, useRef, useEffect } from "react";

function tipHint(tip) {
  if (tip === "DATE") return "DD.MM.YYYY";
  if (tip?.startsWith("TIMESTAMP")) return "DD.MM.YYYY HH24:MI:SS";
  if (tip === "VECTOR") return "[1,2,3,...]";
  return tip ?? "";
}

export default function Forma({ kolone, vrednosti = {}, naslov, onSubmit, onOtkazi, tip }) {
  const [form, setForm] = useState(() =>
    Object.fromEntries(kolone.map(k => [k.naziv, vrednosti[k.naziv] ?? ""]))
  );
  const prviRef = useRef(null);

  useEffect(() => {
    if (prviRef.current) prviRef.current.focus();
  }, []);

  function promeni(naziv, val) {
    setForm(prev => ({ ...prev, [naziv]: val }));
  }

  const labelSacuvaj =
    tip === "insert" ? "Sačuvaj (INSERT)" :
    tip === "update" ? "Sačuvaj (UPDATE)" :
    "Sačuvaj";

  let prviSetan = false;

  return (
    <div
      style={{ marginBottom: 24 }}
      onKeyDown={e => { if (e.key === "Escape") { e.preventDefault(); onOtkazi(); } }}
    >
      {naslov && <h2>{naslov}</h2>}
      <div className="forma">
        {kolone.map(k => {
          const jeClob = k.tip?.includes("CLOB") || k.tip === "JSON";
          const id = `forma-${k.naziv}`;
          const jePrvi = !prviSetan;
          if (!prviSetan) prviSetan = true;
          return (
            <div key={k.naziv} className="forma-polje">
              <label htmlFor={id}>
                {k.naziv}
                {k.pk && <span className="oznaka oznaka--pk">PK</span>}
                <span className="tip-hint">{tipHint(k.tip)}</span>
              </label>
              {jeClob ? (
                <textarea
                  id={id}
                  ref={jePrvi ? prviRef : null}
                  value={form[k.naziv]}
                  onChange={e => promeni(k.naziv, e.target.value)}
                  rows={5}
                />
              ) : (
                <input
                  id={id}
                  ref={jePrvi ? prviRef : null}
                  type="text"
                  value={form[k.naziv]}
                  onChange={e => promeni(k.naziv, e.target.value)}
                  onKeyDown={e => { if (e.key === "Enter") { e.preventDefault(); onSubmit(form); } }}
                />
              )}
            </div>
          );
        })}
      </div>
      <div className="btn-red">
        <button className="btn btn--primarno" onClick={() => onSubmit(form)}>
          {labelSacuvaj}
        </button>
        <button className="btn btn--sporedno" onClick={onOtkazi}>
          Odustani
        </button>
      </div>
    </div>
  );
}
