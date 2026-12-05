async function request(method, path, body) {
  const res = await fetch(`/api${path}`, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined
  });
  if (!res.ok) {
    let msg = `Fehler ${res.status}`;
    try {
      const data = await res.json();
      if (data.detail) msg = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail);
    } catch {}
    throw new Error(msg);
  }
  return res.json();
}

export const api = {
  get: (p) => request('GET', p),
  post: (p, b) => request('POST', p, b ?? {}),
  put: (p, b) => request('PUT', p, b),
  del: (p) => request('DELETE', p)
};

export const AROMAS = [
  { key: 'holz', label: 'Holz', color: '#9c6b3c' },
  { key: 'pfeffer', label: 'Pfeffer', color: '#c2412d' },
  { key: 'gras', label: 'Gras', color: '#7fa34a' },
  { key: 'frucht', label: 'Frucht', color: '#e08a2e' },
  { key: 'creme', label: 'Creme', color: '#e9d29a' },
  { key: 'suess', label: 'Süß', color: '#d9779a' },
  { key: 'nuss', label: 'Nuss', color: '#b08a62' },
  { key: 'schoko', label: 'Schokolade', color: '#5e3b26' },
  { key: 'kaffee', label: 'Kaffee', color: '#3f2a1d' },
  { key: 'toast', label: 'Toast', color: '#c99a5b' },
  { key: 'leder', label: 'Leder', color: '#8a5a44' },
  { key: 'erde', label: 'Erde', color: '#6f5a3e' }
];

export const PROPS = [
  { key: 'preis_leistung', label: 'Preis/Leistung' },
  { key: 'verarbeitung', label: 'Verarbeitung' },
  { key: 'staerke', label: 'Stärke' },
  { key: 'rauchvolumen', label: 'Rauchvolumen' },
  { key: 'zugwiderstand', label: 'Zugwiderstand' },
  { key: 'abbrand', label: 'Abbrandverhalten' },
  { key: 'aromavielfalt', label: 'Aromavielfalt' },
  { key: 'aromaintensitaet', label: 'Aromaintensität' }
];

// Farben für überlagerte Profile im Vergleich
export const COMPARE_COLORS = ['#b5542a', '#2f6f8f', '#6b8e23', '#8e44ad'];

export const euro = (v) =>
  v == null ? '–' : v.toLocaleString('de-DE', { style: 'currency', currency: 'EUR' });

export const dominantAromas = (a, n = 3) =>
  a
    ? AROMAS.filter((x) => a[x.key] != null)
        .sort((x, y) => a[y.key] - a[x.key])
        .slice(0, n)
    : [];
