import { useEffect, useState } from "react";
import { apiFetch, registrujTxCallback } from "../api";

export default function TransakcijaBar() {
  const [pending, setPending] = useState(false);
  const [flash, setFlash] = useState(null); // null | "potvrdjeno" | "ponisteno"

  useEffect(() => {
    registrujTxCallback(setPending);
    apiFetch("/api/transakcija").then(d => setPending(d.pending ?? false));
    return () => registrujTxCallback(null);
  }, []);

  useEffect(() => {
    if (!flash) return;
    const t = setTimeout(() => setFlash(null), 2500);
    return () => clearTimeout(t);
  }, [flash]);

  async function commit() {
    await apiFetch("/api/commit", { method: "POST" });
    setFlash("potvrdjeno");
  }

  async function rollback() {
    await apiFetch("/api/rollback", { method: "POST" });
    setFlash("ponisteno");
  }

  if (flash) {
    return (
      <div className="transakcija-bar transakcija-bar--flash">
        <span className="transakcija-bar__status">
          ✓ {flash === "potvrdjeno" ? "Potvrđeno" : "Poništeno"}
        </span>
      </div>
    );
  }

  return (
    <div className={`transakcija-bar ${pending ? "transakcija-bar--izmena" : "transakcija-bar--cista"}`}>
      <span className="transakcija-bar__status">
        {pending ? "⚠ Nepotvrđena transakcija" : "✓ Nema nepotvrđenih izmena"}
      </span>
      {pending && (
        <>
          <button onClick={commit}>COMMIT</button>
          <button onClick={rollback}>ROLLBACK</button>
        </>
      )}
    </div>
  );
}
