import { writable } from 'svelte/store';

// Laufende Abrufe bei cigarworld: steuert den Ladebalken im Kopf der Seite
export const loading = writable([]);
let seq = 0;

async function request(method, path, body, opts = {}) {
  const token = opts.slow ? { id: ++seq, label: opts.label ?? 'Lade von cigarworld …' } : null;
  if (token) loading.update((l) => [...l, token]);
  try {
    return await doRequest(method, path, body);
  } finally {
    if (token) loading.update((l) => l.filter((x) => x.id !== token.id));
  }
}

async function doRequest(method, path, body) {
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
  get: (p, o) => request('GET', p, undefined, o),
  post: (p, b, o) => request('POST', p, b ?? {}, o),
  put: (p, b, o) => request('PUT', p, b, o),
  del: (p, o) => request('DELETE', p, undefined, o)
};

// Abrufe, die cigarworld kontaktieren (zeigen den Ladebalken)
export const CW = (label) => ({ slow: true, label });

// cigarworld vergibt Werte von 1 bis 8 (eine 0 kommt nicht vor) – Regler und Standardwerte starten bei 1
export const SCALE_MIN = 1;
export const SCALE_MAX = 8;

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
