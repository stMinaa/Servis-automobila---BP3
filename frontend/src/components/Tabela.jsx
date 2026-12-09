import { useState } from "react";

function Celija({ val, tip }) {
  const [prosiren, setProsiren] = useState(false);

  if (val === null || val === undefined) {
    return <td className="null-vrednost"><em>null</em></td>;
  }

  const str = String(val);
  const jeBroj = tip === "NUMBER" || tip === "FLOAT";
  const dugacak = str.length > 60;

  if (dugacak && !prosiren) {
    return (
      <td className="tekst-skracen" onClick={() => setProsiren(true)} title="Klikni za ceo sadržaj">
        {str.slice(0, 60)}<span className="prosiri-span"> … +</span>
      </td>
    );
  }

  return <td className={jeBroj ? "broj" : ""}>{str}</td>;
}

export default function Tabela({ kolone, redovi }) {
  if (!kolone?.length) return null;

  return (
    <div className="tabela-okvir">
      <table>
        <thead>
          <tr>
            {kolone.map(k => (
              <th key={k.naziv} scope="col">
                {k.naziv}
                {k.pk && <span className="oznaka oznaka--pk">PK</span>}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {redovi.length === 0 && (
            <tr><td colSpan={kolone.length} className="null-vrednost">Nema redova</td></tr>
          )}
          {redovi.map((red, i) => (
            <tr key={i}>
              {red.map((val, j) => (
                <Celija key={j} val={val} tip={kolone[j].tip} />
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
