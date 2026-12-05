<script>
  import { onMount, onDestroy } from 'svelte';
  import { api } from '$lib/api.js';
  import { settings, saveSettings } from '$lib/settings.js';

  let status = $state(null);
  let running = $state({});
  let message = $state('');
  let showDoc = $state(false);
  let doc = $state('');
  let timer;

  async function loadStatus() {
    status = await api.get('/status').catch(() => null);
    running = await api.get('/jobs').catch(() => ({}));
    clearTimeout(timer);
    if (Object.keys(running).length) timer = setTimeout(loadStatus, 3000);
  }
  onMount(loadStatus);
  onDestroy(() => clearTimeout(timer));

  async function job(name, text) {
    message = '';
    const r = await api.post(`/jobs/${name}`);
    message = r.file ? `Backup angelegt: ${r.file}` : r.started ? `${text} gestartet – läuft im Hintergrund.` : `${text} läuft bereits.`;
    loadStatus();
  }

  async function toggleDoc() {
    showDoc = !showDoc;
    if (showDoc && !doc) doc = await fetch('/api/project-description').then((r) => (r.ok ? r.text() : 'Nicht gefunden.'));
  }

  const fmt = (iso) => (iso ? new Date(iso).toLocaleString('de-DE', { dateStyle: 'medium', timeStyle: 'short' }) : '–');
  const themes = [
    { v: 'system', l: 'Wie das Gerät' },
    { v: 'light', l: 'Hell' },
    { v: 'dark', l: 'Dunkel' }
  ];
</script>

<div class="page grid">
  <h1>Einstellungen</h1>

  <section class="card grid">
    <h2>Darstellung</h2>
    <div class="row">
      {#each themes as t}
        <label class="radio"><input type="radio" name="theme" value={t.v} checked={$settings.theme === t.v}
          onchange={() => saveSettings({ theme: t.v })} /> {t.l}</label>
      {/each}
    </div>
    <label class="inline">
      Vorschau in der Sammlung
      <select value={$settings.preview} onchange={(e) => saveSettings({ preview: e.currentTarget.value })}>
        <option value="dynamic">Dynamisch (Bild, Aroma beim Drüberfahren)</option>
        <option value="aroma">Aromadiagramm</option>
        <option value="image">Zigarrenbild</option>
      </select>
    </label>
    <label class="radio">
      <input type="checkbox" checked={$settings.take_from_humidor}
        onchange={(e) => saveSettings({ take_from_humidor: e.currentTarget.checked })} />
      Beim Eintragen einer Session „1 Stück aus dem Humidor nehmen“ vorauswählen
    </label>
    <p class="muted small">Diese Einstellungen gelten auf allen Geräten.</p>
  </section>

  <section class="card grid">
    <h2>Backup</h2>
    <div class="backup">
      <div>
        <strong>Komplett-Backup</strong>
        <p class="muted small">
          Ein ZIP mit Datenbank, Bildern, dem kompletten Quellcode und der Projektbeschreibung
          (<code>PROJECT.md</code>). Damit lässt sich Cigarumo jederzeit wiederherstellen und mit jeder KI
          weiterentwickeln – ohne diesen Chat.
        </p>
      </div>
      <a class="btn" href="/api/backup/full" download>Herunterladen</a>
    </div>
    <div class="backup">
      <div>
        <strong>Nur die Datenbank</strong>
        <p class="muted small">Kleine Datei mit allen Zigarren, Sessions, Preisen und Spielrunden.</p>
      </div>
      <a class="btn ghost" href="/api/backup/latest" download>Herunterladen</a>
    </div>
    <div class="row">
      <button class="ghost" onclick={() => job('backup', 'Backup')}>Backup jetzt auf dem Pi anlegen</button>
      <span class="muted small">
        Automatisch jede Nacht um 03:30 · {status?.backups ?? 0} Backups vorhanden · letztes: {status?.last_backup ?? '–'}
      </span>
    </div>
  </section>

  <section class="card grid">
    <h2>Abgleich mit cigarworld</h2>
    <table>
      <tbody>
        <tr><th>Preise und Daten</th><td>{fmt(status?.prices_last_run)} {status?.prices_last_result ? `· ${status.prices_last_result}` : ''}<br /><span class="muted small">automatisch montags 04:40</span></td></tr>
        <tr><th>Suchindex</th><td>{status?.counts.catalog?.toLocaleString('de-DE')} Formate · {fmt(status?.catalog_updated)}<br /><span class="muted small">automatisch montags 04:10</span></td></tr>
        <tr><th>Noch zu ergänzen</th><td>{status?.pending ?? 0} Zigarren</td></tr>
        <tr><th>Letzter Fehler</th><td class:error={status?.last_error}>{status?.last_error ?? 'keiner'}</td></tr>
      </tbody>
    </table>
    <div class="row">
      <button class="ghost" disabled={running.prices} onclick={() => job('prices', 'Preisabgleich')}>{running.prices ? 'Preisabgleich läuft …' : 'Preise jetzt abrufen'}</button>
      <button class="ghost" disabled={running.catalog} onclick={() => job('catalog', 'Suchindex')}>{running.catalog ? 'Suchindex läuft …' : 'Suchindex aktualisieren'}</button>
      <button class="ghost" disabled={running.enrich || !status?.pending} onclick={() => job('enrich', 'Ergänzen')}>{running.enrich ? 'Ergänze …' : 'Fehlende Daten ergänzen'}</button>
    </div>
    {#if message}<p class="small">{message}</p>{/if}
    <p class="muted small">Abrufe laufen höflich langsam (eine Anfrage alle 5 Sekunden) – bei vielen Zigarren dauert es einige Minuten.</p>
  </section>

  <section class="card grid">
    <h2>Über diese Installation</h2>
    {#if status}
      <table>
        <tbody>
          <tr><th>Zigarren</th><td>{status.counts.cigars} ({status.counts.brands} Marken, {status.counts.series} Serien)</td></tr>
          <tr><th>Humidor</th><td>{status.counts.humidor} Stück</td></tr>
          <tr><th>Sessions</th><td>{status.counts.sessions}</td></tr>
          <tr><th>Spielrunden</th><td>{status.counts.game_rounds}</td></tr>
          <tr><th>Gespeicherte Abrufe</th><td>{status.counts.snapshots} · {status.counts.reviews} Rezensionen</td></tr>
          <tr><th>Datenbank</th><td>{status.db_size_kb} KB · {status.images} Bilder</td></tr>
          <tr><th>Version</th><td>{status.version ?? '–'}</td></tr>
        </tbody>
      </table>
    {/if}
    <div><button class="ghost" onclick={toggleDoc}>{showDoc ? 'Projektbeschreibung ausblenden' : 'Projektbeschreibung anzeigen'}</button></div>
    {#if showDoc}<pre class="doc">{doc}</pre>{/if}
  </section>
</div>

<style>
  .radio { display: flex; flex-direction: row; align-items: center; gap: 8px; color: var(--ink); }
  .inline { display: flex; flex-direction: row; align-items: center; gap: 10px; flex-wrap: wrap; }
  .backup { display: flex; justify-content: space-between; align-items: center; gap: 16px; border-bottom: 1px solid var(--line); padding-bottom: 12px; }
  .backup p { margin: 4px 0 0; }
  th { width: 35%; }
  .doc { white-space: pre-wrap; font-size: 0.8rem; max-height: 60vh; overflow: auto; background: var(--bg); padding: 12px; border-radius: 8px; }
  @media (max-width: 700px) { .backup { flex-direction: column; align-items: flex-start; } }
</style>
