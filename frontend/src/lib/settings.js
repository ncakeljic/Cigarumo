import { writable } from 'svelte/store';
import { api } from './api.js';

// Einstellungen liegen auf dem Pi (für alle Geräte gleich), mit Kopie im Browser gegen Flackern
const DEFAULTS = { theme: 'system', preview: 'dynamic', take_from_humidor: true };

function cached() {
  try {
    return { ...DEFAULTS, ...JSON.parse(localStorage.getItem('cigarumo.settings') ?? '{}') };
  } catch {
    return { ...DEFAULTS };
  }
}

export const settings = writable(cached());

settings.subscribe((s) => {
  try {
    localStorage.setItem('cigarumo.settings', JSON.stringify(s));
  } catch {}
  if (typeof document !== 'undefined') document.documentElement.dataset.theme = s.theme;
});

export async function loadSettings() {
  try {
    settings.set({ ...DEFAULTS, ...(await api.get('/settings')) });
  } catch {}
}

export async function saveSettings(patch) {
  settings.update((s) => ({ ...s, ...patch }));
  try {
    settings.set({ ...DEFAULTS, ...(await api.put('/settings', patch)) });
  } catch {}
}
