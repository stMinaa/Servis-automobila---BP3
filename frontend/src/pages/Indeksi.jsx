import { useEffect, useState } from "react";
import { apiFetch } from "../api";
import ProbeGrupa from "../components/ProbeGrupa";

export default function Indeksi() {
  const [indeksi, setIndeksi] = useState([]);
  const [probe, setProbe] = useState([]);

  useEffect(() => {
    document.title = "Indeksi · Servis automobila";
    apiFetch("/api/opt/indeksi").then(r => setIndeksi(r.indeksi || []));
    apiFetch("/api/probe/indeksi").then(r => setProbe(r.probe || []));
  }, []);

  return (
    <div>
      <h1>4.1 Definisanje i analiza indeksa</h1>
      <p className="stranica-opis">
        Tri B*-stabla indeksa ubrzavaju najčešće upite: pretraga po šasiji vozila,
        po datumu kreiranja naloga i po komitentu + datumu računa.
      </p>

      <h2>Objekti u bazi</h2>
      <table className="opt-objekti-tabela">
        <thead>
          <tr>
            <th>Naziv</th><th>Tip</th><th>Tabela</th><th>Kolone</th>
            <th>Jedinstven</th><th>Status</th>
          </tr>
        </thead>
        <tbody>
          {indeksi.map(ix => (
            <tr key={ix.naziv}>
              <td><strong>{ix.naziv}</strong></td>
              <td>{ix.tip}</td>
              <td>{ix.tabela}</td>
              <td>{ix.kolone.join(", ")}</td>
              <td>{ix.jedinstven}</td>
              <td className={ix.status === "VALID" ? "status-ok" : "status-err"}>{ix.status}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <ProbeGrupa probe={probe} />
    </div>
  );
}
