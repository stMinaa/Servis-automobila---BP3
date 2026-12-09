import { useEffect, useState } from "react";
import { apiFetch } from "../api";
import ProbeGrupa from "../components/ProbeGrupa";
import Tabela from "../components/Tabela";

function PregledTabele({ ime, filterKol, filterVal, osveziBrojac }) {
  const [data, setData] = useState(null);
  useEffect(() => {
    let url = `/api/tabela/${ime}?stranica=1`;
    if (filterKol && filterVal) url += `&filter_kol=${filterKol}&filter_val=${filterVal}`;
    apiFetch(url).then(setData);
  }, [ime, filterKol, filterVal, osveziBrojac]);
  if (!data) return <div className="text-muted">Učitava se...</div>;
  return (
    <div className="pregled-tabela-sekcija">
      <h4>{ime}{filterVal ? ` (${filterKol}=${filterVal})` : ""}</h4>
      <Tabela kolone={data.kolone || []} redovi={data.redovi || []} />
    </div>
  );
}

export default function StoringDerivable() {
  const [status, setStatus] = useState({ trigeri: [], kolone: [] });
  const [osveziBrojac, setOsveziBrojac] = useState(0);
  const [probe, setProbe] = useState([]);

  useEffect(() => {
    document.title = "Storing Derivable Values · Servis automobila";
    apiFetch("/api/opt/sume-status").then(setStatus);
    apiFetch("/api/probe/sdv").then(r => setProbe(r.probe || []));
  }, []);

  function osvezi() { setOsveziBrojac(n => n + 1); }

  return (
    <div>
      <h1>4.4 Storing Derivable Values – sume računa</h1>
      <p className="stranica-opis">
        Kolone <strong>UkupnaOsnovica</strong>, <strong>UkupanPDV</strong>,
        <strong> UkupanIznos</strong> na tabeli <strong>Racun</strong> automatski se
        ažuriraju trigеrom <strong>trg_sr_iznosi</strong> posle svake izmene stavki.
        Direktna izmena suma je zabranjena trigеrom <strong>trg_rac_bu_iznosi_zabrana</strong>.
      </p>

      <h2>Objekti u bazi</h2>
      <table className="opt-objekti-tabela">
        <thead>
          <tr><th>Tip</th><th>Naziv</th><th>Tip/Dogadjaj</th><th>Status</th></tr>
        </thead>
        <tbody>
          {status.kolone.map(k => (
            <tr key={k.naziv}>
              <td>KOLONA</td>
              <td><strong>Racun.{k.naziv}</strong></td>
              <td>{k.tip} DEFAULT {k.default ?? "–"}</td>
              <td>–</td>
            </tr>
          ))}
          {status.trigeri.map(t => (
            <tr key={t.naziv}>
              <td>TRIGER</td>
              <td><strong>{t.naziv}</strong></td>
              <td className="font-sm">{t.tip} {t.dogadjaj}</td>
              <td className={t.status === "ENABLED" ? "status-ok" : "status-err"}>{t.status}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h2>Podaci – Racun 5001 i njegove stavke</h2>
      <div className="grid-1-2">
        <PregledTabele
          ime="RACUN"
          filterKol="BROJRACUNA"
          filterVal="5001"
          osveziBrojac={osveziBrojac}
        />
        <PregledTabele
          ime="STAVKARACUNA"
          filterKol="BROJRACUNA"
          filterVal="5001"
          osveziBrojac={osveziBrojac}
        />
      </div>

      <ProbeGrupa probe={probe} onOsvezi={osvezi} />
    </div>
  );
}
