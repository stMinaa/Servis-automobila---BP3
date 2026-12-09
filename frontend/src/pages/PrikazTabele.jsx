import { useState, useEffect } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import { apiFetch } from "../api";
import Tabela from "../components/Tabela";
import PorukaBaze from "../components/PorukaBaze";
import Paginacija from "../components/Paginacija";
import Forma from "../components/Forma";

export default function PrikazTabele() {
  const { ime } = useParams();
  const [searchParams, setSearchParams] = useSearchParams();
  const stranica = Math.max(1, Number(searchParams.get("stranica")) || 1);

  const [podaci, setPodaci] = useState(null);
  const [ucitava, setUcitava] = useState(true);
  const [rezim, setRezim] = useState(null); // null | "insert" | {originalRed}
  const [rezultat, setRezultat] = useState(null);

  async function ucitaj(str) {
    setUcitava(true);
    const data = await apiFetch(`/api/tabela/${ime}?stranica=${str}`);
    setPodaci(data);
    setUcitava(false);
  }

  useEffect(() => {
    document.title = `${ime} · Servis automobila`;
    setRezim(null);
    setRezultat(null);
    ucitaj(stranica);
  }, [ime, stranica]);

  function promeniStranicu(nova) {
    setSearchParams({ stranica: nova });
  }

  function redKaoObjekat(red) {
    return Object.fromEntries(
      podaci.kolone.map((k, i) => [k.naziv, red[i] === null ? "" : String(red[i])])
    );
  }

  function pkObjekat(red) {
    return Object.fromEntries(
      podaci.kolone.filter(k => k.pk).map(k => {
        const idx = podaci.kolone.indexOf(k);
        return [k.naziv, red[idx]];
      })
    );
  }

  async function sacuvajInsert(form) {
    const popunjeni = Object.fromEntries(Object.entries(form).filter(([, v]) => v !== ""));
    const data = await apiFetch(`/api/tabela/${ime}`, {
      method: "POST",
      body: JSON.stringify(popunjeni),
    });
    setRezultat({ ...data, _op: "insert" });
    if (!data.greska) {
      setRezim(null);
      ucitaj(stranica);
    }
  }

  async function sacuvajUpdate(form, originalRed) {
    const pk = pkObjekat(originalRed);
    const izmene = {};
    podaci.kolone.forEach((k, i) => {
      const origStr = originalRed[i] === null ? "" : String(originalRed[i]);
      if (form[k.naziv] !== origStr) izmene[k.naziv] = form[k.naziv];
    });
    if (Object.keys(izmene).length === 0) {
      setRezultat({ greska: "Nije promenjena nijedna vrednost.", sql: "", bind: {}, _op: "update" });
      return;
    }
    const data = await apiFetch(`/api/tabela/${ime}`, {
      method: "PUT",
      body: JSON.stringify({ pk, izmene }),
    });
    setRezultat({ ...data, _op: "update" });
    if (!data.greska) {
      setRezim(null);
      ucitaj(stranica);
    }
  }

  async function obrisi(red) {
    const pk = pkObjekat(red);
    const data = await apiFetch(`/api/tabela/${ime}`, {
      method: "DELETE",
      body: JSON.stringify({ pk }),
    });
    setRezultat({ ...data, _op: "delete" });
    if (!data.greska) ucitaj(stranica);
  }

  const jeInsert = rezim === "insert";
  const jeUpdate = rezim !== null && rezim !== "insert";

  return (
    <>
      <h1>{ime}</h1>
      <p className="stranica-opis">Prikaz i izmena podataka iz šeme SERVIS.</p>

      {podaci && !rezim && (
        <PorukaBaze
          sql={podaci.sql}
          bind={podaci.bind}
          rezultat={`${(podaci.ukupno ?? 0).toLocaleString("sr-RS")} redova ukupno`}
          greska={podaci.greska}
        />
      )}

      {rezultat && (
        <>
          <PorukaBaze
            sql={rezultat.sql}
            bind={rezultat.bind}
            rezultat={
              rezultat.greska ? null :
              rezultat._op === "insert" ? `${rezultat.redova ?? 1} red unesen` :
              rezultat._op === "update" ? `${rezultat.redova ?? 1} red izmenjen` :
              rezultat._op === "delete" ? `${rezultat.redova ?? 0} red obrisan` :
              "OK"
            }
            greska={rezultat.greska}
          />
          {!rezultat.greska && rezultat.sql2 && (
            <PorukaBaze
              sql={rezultat.sql2}
              bind={rezultat.bind2}
              rezultat={rezultat.greska2 ? null : "Embedding ažuriran"}
              greska={rezultat.greska2}
            />
          )}
          {rezultat.red && (
            <>
              <h2>Re-pročitani red</h2>
              <Tabela kolone={podaci.kolone} redovi={[rezultat.red]} />
            </>
          )}
        </>
      )}

      {jeInsert && podaci && (
        <Forma
          kolone={podaci.kolone}
          naslov="Novi unos"
          tip="insert"
          onSubmit={sacuvajInsert}
          onOtkazi={() => { setRezim(null); setRezultat(null); }}
        />
      )}

      {jeUpdate && podaci && (
        <Forma
          kolone={podaci.kolone}
          vrednosti={redKaoObjekat(rezim.originalRed)}
          naslov="Izmena reda"
          tip="update"
          onSubmit={form => sacuvajUpdate(form, rezim.originalRed)}
          onOtkazi={() => { setRezim(null); setRezultat(null); }}
        />
      )}

      {!rezim && podaci && !podaci.greska && (
        <>
          <div className="btn-red">
            <button
              className="btn btn--primarno"
              onClick={() => { setRezultat(null); setRezim("insert"); }}
            >
              + Novi unos
            </button>
          </div>
          <Paginacija
            stranica={stranica}
            ukupno={podaci.ukupno}
            poStrani={podaci.po_strani}
            onChange={promeniStranicu}
          />
          <TabelaSaAkcijama
            kolone={podaci.kolone}
            redovi={podaci.redovi}
            onIzmeni={red => { setRezultat(null); setRezim({ originalRed: red }); }}
            onObrisi={red => { setRezultat(null); obrisi(red); }}
          />
        </>
      )}

      {ucitava && <p className="ucitavanje-poruka">Učitavanje…</p>}
    </>
  );
}

function TabelaSaAkcijama({ kolone, redovi, onIzmeni, onObrisi }) {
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
            <th scope="col" className="th-akcije"></th>
          </tr>
        </thead>
        <tbody>
          {redovi.length === 0 && (
            <tr><td colSpan={kolone.length + 1} className="null-vrednost">Nema redova</td></tr>
          )}
          {redovi.map((red, i) => (
            <tr key={i}>
              {red.map((val, j) => (
                <CelijaRed key={j} val={val} tip={kolone[j].tip} />
              ))}
              <td className="td-akcije">
                <button className="btn-akcija btn-akcija--izmeni" onClick={() => onIzmeni(red)}>
                  Izmeni
                </button>
                <button className="btn-akcija btn-akcija--obrisi" onClick={() => onObrisi(red)}>
                  Obriši
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function CelijaRed({ val, tip }) {
  const [prosiren, setProsiren] = useState(false);
  if (val === null || val === undefined)
    return <td className="null-vrednost"><em>null</em></td>;
  const str = String(val);
  const jeBroj = tip === "NUMBER" || tip === "FLOAT";
  if (str.length > 60 && !prosiren) {
    return (
      <td className="tekst-skracen" onClick={() => setProsiren(true)}>
        {str.slice(0, 60)}<span className="prosiri-span"> … +</span>
      </td>
    );
  }
  return <td className={jeBroj ? "broj" : ""}>{str}</td>;
}
