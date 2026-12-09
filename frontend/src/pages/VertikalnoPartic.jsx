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
      {data.ukupno > data.po_strani && (
        <div className="text-muted font-xs">
          Prikazano {data.redovi?.length} / {data.ukupno} redova
        </div>
      )}
    </div>
  );
}

const TAB_TABELE = ["ZAPISNIK", "ZAPISNIKNAPOMENE", "ZAPISNIKPUN"];

function TabeleTabs({ filterVal, osveziBrojac }) {
  const [aktivni, setAktivni] = useState(0);
  return (
    <div className="tabovi">
      <div className="tabovi-zaglavlje">
        {TAB_TABELE.map((ime, i) => (
          <button
            key={ime}
            className={`tab-dugme${aktivni === i ? " tab-dugme--aktivan" : ""}`}
            onClick={() => setAktivni(i)}
          >
            {ime}
          </button>
        ))}
      </div>
      <div className="tabovi-sadrzaj">
        <PregledTabele
          ime={TAB_TABELE[aktivni]}
          filterKol="BROJZAPISNIKA"
          filterVal={filterVal}
          osveziBrojac={osveziBrojac}
        />
      </div>
    </div>
  );
}

export default function VertikalnoPartic() {
  const [status, setStatus] = useState({ objekti: [] });
  const [filterVal, setFilterVal] = useState("1");
  const [osveziBrojac, setOsveziBrojac] = useState(0);
  const [probe, setProbe] = useState([]);

  useEffect(() => {
    document.title = "Vertikalno particionisanje · Servis automobila";
    apiFetch("/api/opt/zapisnik-status").then(setStatus);
    apiFetch("/api/probe/vertikalno").then(r => setProbe(r.probe || []));
  }, []);

  function osvezi() { setOsveziBrojac(n => n + 1); }

  return (
    <div>
      <h1>4.3 Vertikalno particionisanje</h1>
      <p className="stranica-opis">
        Tabela <strong>Zapisnik</strong> vertikalno podeljena: duge tekstualne napomene
        (PosebnaZapazanja, DopunskeNapomene) izdvojene u <strong>ZapisnikNapomene</strong>.
        Pogled <strong>ZapisnikPun</strong> (LEFT JOIN) rekonstruiše originalnu strukturu;
        INSTEAD OF INSERT triger raspoređuje unos u obe tabele.
      </p>

      <h2>Objekti u bazi</h2>
      <table className="opt-objekti-tabela">
        <thead>
          <tr><th>Tip</th><th>Naziv</th><th>Status</th><th>Napomena</th></tr>
        </thead>
        <tbody>
          {status.objekti.map(o => (
            <tr key={o.naziv}>
              <td>{o.tip}</td>
              <td><strong>{o.naziv}</strong></td>
              <td className={
                ["VALID", "ENABLED"].includes(o.status) ? "status-ok" : "status-err"
              }>{o.status}</td>
              <td className="font-sm text-muted">{o.detalj || ""}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h2>Podaci</h2>
      <div className="tab-filter-red">
        <label htmlFor="filter-zapisnik" className="text-muted">Filter BrojZapisnika:</label>
        <input
          id="filter-zapisnik"
          type="text"
          value={filterVal}
          onChange={e => setFilterVal(e.target.value)}
          className="input-kratki"
        />
        <button className="btn btn--sporedno" onClick={osvezi}>Osveži</button>
      </div>
      <TabeleTabs filterVal={filterVal} osveziBrojac={osveziBrojac} />

      <ProbeGrupa probe={probe} onOsvezi={osvezi} />
    </div>
  );
}
