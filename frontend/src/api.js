let _txCallback = null;

export function registrujTxCallback(fn) {
  _txCallback = fn;
}

export async function apiFetch(path, options = {}) {
  try {
    const res = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
    const data = await res.json();
    if (_txCallback && typeof data.pending === "boolean") {
      _txCallback(data.pending);
    }
    return data;
  } catch (e) {
    return { greska: "MREZA:Aplikacija ne može da dobije odgovor od servera.", _mreza: true };
  }
}
