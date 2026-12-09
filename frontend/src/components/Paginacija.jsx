export default function Paginacija({ stranica, ukupno, poStrani, onChange }) {
  const ukupnoStrana = Math.ceil(ukupno / poStrani);
  if (ukupnoStrana <= 1) return null;

  return (
    <div className="paginacija">
      <button disabled={stranica <= 1} onClick={() => onChange(1)}>
        Prva
      </button>
      <button disabled={stranica <= 1} onClick={() => onChange(stranica - 1)}>
        ← Prethodna
      </button>
      <span>
        {stranica.toLocaleString("sr-RS")} / {ukupnoStrana.toLocaleString("sr-RS")}
        <span className="paginacija-ukupno"> ({ukupno.toLocaleString("sr-RS")} redova)</span>
      </span>
      <button disabled={stranica >= ukupnoStrana} onClick={() => onChange(stranica + 1)}>
        Sledeća →
      </button>
      <button disabled={stranica >= ukupnoStrana} onClick={() => onChange(ukupnoStrana)}>
        Poslednja
      </button>
    </div>
  );
}
