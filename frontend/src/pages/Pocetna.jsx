import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiFetch } from "../api";

function KarticaMrezica({ stavke }) {
  return (
    <div className="kartica-mrezica">
      {stavke.map(s => (
        <Link
          key={s.ime}
          to={`/tabela/${s.ime}`}
          className={`kartica-link kartica-link--${s.kategorija}`}
        >
          {s.ime}
        </Link>
      ))}
    </div>
  );
}

export default function Pocetna() {
  const [tabele, setTabele] = useState([]);
  const [pogledi, setPogledi] = useState([]);

  useEffect(() => {
    document.title = "Tabele i pogledi · Servis automobila";
    apiFetch("/api/tabele").then(setTabele);
    apiFetch("/api/pogledi").then(setPogledi);
  }, []);

  return (
    <>
      <h1>Tabele i pogledi</h1>
      <p className="stranica-opis">Generički CRUD za sve tabele i poglede iz šeme SERVIS.</p>

      <h2>Tabele ({tabele.length})</h2>
      <KarticaMrezica stavke={tabele} />

      <h2>Pogledi ({pogledi.length})</h2>
      <KarticaMrezica stavke={pogledi} />
    </>
  );
}
