import { BrowserRouter, Routes, Route, NavLink } from "react-router-dom";
import TransakcijaBar from "./components/TransakcijaBar";
import Pocetna from "./pages/Pocetna";
import PrikazTabele from "./pages/PrikazTabele";
import PrimerDenorm from "./pages/PrimerDenorm";
import Indeksi from "./pages/Indeksi";
import HorizontalnoPartic from "./pages/HorizontalnoPartic";
import VertikalnoPartic from "./pages/VertikalnoPartic";
import HardCodedValues from "./pages/HardCodedValues";
import StoringDerivable from "./pages/StoringDerivable";
import Deo4Json from "./pages/Deo4Json";
import Deo4Vektor from "./pages/Deo4Vektor";
import "./index.css";

const NAV_GRUPE = [
  {
    label: "1. Tabele",
    stavke: [{ to: "/", label: "Tabele i pogledi" }],
  },
  {
    label: "2. Denormalizacija i trigeri",
    stavke: [
      { subLabel: "2.1 Narušavanje 2NF" },
      { to: "/denorm/deo-naloga",        label: "DeoNaloga",              uvucen: true },
      { to: "/denorm/operacija-naloga",  label: "OperacijaNaloga",         uvucen: true },
      { to: "/denorm/stavka-racuna",     label: "StavkaRačuna",            uvucen: true },
      { to: "/denorm/zapisnik",          label: "Zapisnik",                uvucen: true },
      { subLabel: "2.2 Narušavanje 3NF" },
      { to: "/denorm/garancija",         label: "DatumPočetkaGarancije",   uvucen: true },
      { to: "/denorm/avans",             label: "AvansniRačun – Komitent", uvucen: true },
    ],
  },
  {
    label: "3. Optimizacija baze podataka",
    stavke: [
      { to: "/opt/indeksi",           label: "4.1 Indeksi" },
      { to: "/opt/horizontalno",      label: "4.2 Horizontalno particionisanje" },
      { to: "/opt/vertikalno",        label: "4.3 Vertikalno particionisanje" },
      { to: "/opt/hard-coded-values", label: "4.4 Hard-Coded Values" },
      { to: "/opt/sume-racuna",       label: "4.4 Storing Derivable Values" },
    ],
  },
  {
    label: "4. Unapređenje baze podataka",
    stavke: [
      { to: "/deo4/json",   label: "Višemodelnost – JSON (tehnički podaci vozila)" },
      { to: "/deo4/vektor", label: "Nova mogućnost SUBP-a – vektorska pretraga" },
    ],
  },
];

function Meni() {
  return (
    <nav className="meni">
      {NAV_GRUPE.map(g => (
        <div key={g.label}>
          <div className="meni-grupa-label">{g.label}</div>
          {g.stavke.map((s, i) => {
            if (s.subLabel) {
              return <div key={`sub-${i}`} className="meni-podgrupa-label">{s.subLabel}</div>;
            }
            return (
              <NavLink
                key={s.to}
                to={s.to}
                end={s.to === "/"}
                className={({ isActive }) =>
                  [isActive ? "active" : "", s.uvucen ? "uvucen" : ""].filter(Boolean).join(" ")
                }
              >
                {s.label}
              </NavLink>
            );
          })}
        </div>
      ))}
    </nav>
  );
}

function Stub({ naziv }) {
  return <div><h1>{naziv}</h1><div className="u-izradi">U izradi</div></div>;
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="layout">
        <header className="header">
          <span className="header-naslov">Servis automobila – BP3</span>
          <TransakcijaBar />
        </header>
        <Meni />
        <div className="sadrzaj">
          <Routes>
            <Route path="/"                      element={<Pocetna />} />
            <Route path="/tabela/:ime"           element={<PrikazTabele />} />
            <Route path="/denorm/:id"            element={<PrimerDenorm />} />
            <Route path="/opt/indeksi"           element={<Indeksi />} />
            <Route path="/opt/horizontalno"      element={<HorizontalnoPartic />} />
            <Route path="/opt/vertikalno"        element={<VertikalnoPartic />} />
            <Route path="/opt/hard-coded-values" element={<HardCodedValues />} />
            <Route path="/opt/sume-racuna"       element={<StoringDerivable />} />
            <Route path="/deo4/json"             element={<Deo4Json />} />
            <Route path="/deo4/vektor"           element={<Deo4Vektor />} />
          </Routes>
        </div>
      </div>
    </BrowserRouter>
  );
}
