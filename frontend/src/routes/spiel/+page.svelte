<script>
  // Aroma-Spiel: Aromen einer Zigarre selbst einschätzen, dann mit cigarworld vergleichen.
  import { onMount } from 'svelte';
  import { api, AROMAS } from '$lib/api.js';
  import AromaRose from '$lib/AromaRose.svelte';

  const YOU = '#2f6f8f';
  let candidates = $state([]);
  let stats = $state(null);
  let cigar = $state(null);
  let guess = $state(blank());
  let result = $state(null);
  let busy = $state(false);
  let error = $state('');

  function blank() {
    return Object.fromEntries(AROMAS.map((a) => [a.key, 0]));
  }

  async function loadAll() {
    candidates = await api.get('/game/candidates');
    stats = await api.get('/game/stats');
  }
  onMount(loadAll);

  function pick(c) {
    cigar = c;
    guess = blank();
    result = null;
    error = '';
  }
  function random() {
    if (!candidates.length) return;
    // noch nie gespielte Zigarren bevorzugen
    const fresh = candidates.filter((c) => !c.played && c.id !== cigar?.id);
    const pool = fresh.length ? fresh : candidates.filter((c) => c.id !== cigar?.id);
    pick(pool[Math.floor(Math.random() * pool.length)] ?? candidates[0]);
  }

  async function reveal() {
    busy = true;
    try {
      result = await api.post(`/game/${cigar.id}/guess`, { aromas: guess });
      stats = await api.get('/game/stats');
      candidates = candidates.map((c) => (c.id === cigar.id ? { ...c, played: c.played + 1 } : c));
    } catch (e) {
      error = e.message;
    }
    busy = false;
  }

  const verdict = (s) =>
    s >= 85 ? 'Profi-Gaumen!' : s >= 70 ? 'Sehr gut getroffen' : s >= 50 ? 'Ordentlich' : s >= 30 ? 'Da geht noch was' : 'Übung macht den Meister';
  const diffClass = (d) => (Math.abs(d) <= 1 ? 'good' : Math.abs(d) === 2 ? 'mid' : 'bad');
  const label = (k) => AROMAS.find((a) => a.key === k)?.label;
  const isRecord = $derived(result && (result.previous_best == null || result.score > result.previous_best));

  const tendencies = $derived(
    stats?.per_aroma
      ? Object.entries(stats.per_aroma)
          .filter(([, v]) => v != null && Math.abs(v) >= 0.8)
          .sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))
          .slice(0, 4)
      : []
  );
</script>

<div class="page">
  <h1>Aroma-Spiel</h1>
  <p class="muted intro">
    Schätz die Aromen einer Zigarre selbst ein – aus der Erinnerung oder während Du sie rauchst – und vergleich
    Dein Diagramm dann mit dem Durchschnitt der cigarworld-Community.
  </p>

  <div class="layout">
    <div class="main">
      {#if !cigar}
        <div class="card start">
          <h2>Welche Zigarre?</h2>
          <button onclick={random} disabled={!candidates.length}>🎲 Zufällige Zigarre</button>
          <select onchange={(e) => pick(candidates.find((c) => c.id === Number(e.currentTarget.value)))}>
            <option value="">… oder aus der Sammlung wählen</option>
            {#each candidates as c}<option value={c.id}>{c.name}{c.played ? ` (${c.played}× gespielt)` : ''}</option>{/each}
          </select>
          {#if !candidates.length}<p class="muted small">Es gibt noch keine Zigarre mit Aromaprofil.</p>{/if}
        </div>
      {:else}
        <div class="card">
          <div class="cigar">
            {#if cigar.image}<img class="product" src={cigar.image} alt="" />{/if}
            <div>
              <h2>{cigar.name}</h2>
              <div class="row">
                <button class="ghost small" onclick={random}>Andere Zigarre</button>
                <button class="ghost small" onclick={() => (cigar = null)}>Liste</button>
              </div>
            </div>
          </div>

          {#if !result}
            <div class="board">
              <AromaRose profiles={[{ values: guess }]} size={320} />
              <div class="sliders">
                {#each AROMAS as a}
                  <label class="slider">
                    <span><i style="background:{a.color}"></i>{a.label}<strong>{guess[a.key]}</strong></span>
                    <input type="range" min="0" max="8" bind:value={guess[a.key]} />
                  </label>
                {/each}
              </div>
            </div>
            <div class="row actions">
              <button onclick={reveal} disabled={busy}>Auflösen</button>
              <button class="ghost" onclick={() => (guess = blank())}>Zurücksetzen</button>
              <span class="muted small">Skala 0 (nicht da) bis 8 (dominant)</span>
            </div>
          {:else}
            <div class="score">
              <div class="big">{result.score}<span>/100</span></div>
              <div>
                <strong>{verdict(result.score)}</strong>
                {#if isRecord}<span class="chip record">Neuer Rekord für diese Zigarre</span>{/if}
                <div class="muted small">
                  {result.hits.length} von 12 Aromen auf ±1 getroffen ·
                  Dominant laut {result.source === 'excel' ? 'Deiner Excel' : 'cigarworld'}: {result.dominant.map(label).join(', ')}
                </div>
              </div>
            </div>
            <div class="board">
              <div>
                <AromaRose profiles={[{ values: result.truth }, { values: result.guess, color: YOU }]} size={320} />
                <p class="muted small legend">Farbig: {result.source === 'excel' ? 'Werte aus Deiner Excel' : 'cigarworld-Community'} · <span style="color:{YOU}">Blaue Linie: Du</span></p>
              </div>
              <table class="diffs">
                <thead><tr><th>Aroma</th><th>Du</th><th>Wert</th><th></th></tr></thead>
                <tbody>
                  {#each AROMAS as a}
                    {@const d = result.diffs[a.key]}
                    <tr>
                      <td>{a.label}</td>
                      <td>{result.guess[a.key]}</td>
                      <td>{result.truth[a.key]}</td>
                      <td class={diffClass(d)}>{d === 0 ? '✓' : d > 0 ? `+${d}` : d}</td>
                    </tr>
                  {/each}
                </tbody>
              </table>
            </div>
            <div class="row actions">
              <button onclick={random}>Nächste Zigarre</button>
              <button class="ghost" onclick={() => pick(cigar)}>Diese nochmal</button>
              <a class="btn ghost" href="/cigar/{cigar.id}">Zum Steckbrief</a>
            </div>
          {/if}
          {#if error}<p class="error">{error}</p>{/if}
        </div>
      {/if}
    </div>

    <aside class="card stats">
      <h2>Deine Statistik</h2>
      {#if stats?.rounds}
        <div class="kpis">
          <div><strong>{stats.rounds}</strong><span>Runden</span></div>
          <div><strong>{stats.avg}</strong><span>Ø Punkte</span></div>
          <div><strong>{stats.best}</strong><span>Bestwert</span></div>
        </div>
        {#if tendencies.length}
          <h3>Deine Tendenz</h3>
          <ul class="tend">
            {#each tendencies as [k, v]}
              <li>{label(k)}: <strong>{v > 0 ? 'überschätzt' : 'unterschätzt'}</strong> <span class="muted">({v > 0 ? '+' : ''}{String(v).replace('.', ',')})</span></li>
            {/each}
          </ul>
        {/if}
        <h3>Letzte Runden</h3>
        <ul class="recent">
          {#each stats.recent as r}
            <li><span>{r.name}</span><strong>{r.score}</strong></li>
          {/each}
        </ul>
      {:else}
        <p class="muted small">Noch keine Runde gespielt.</p>
      {/if}
    </aside>
  </div>
</div>

<style>
  .intro { max-width: 720px; }
  .layout { display: grid; gap: 16px; grid-template-columns: minmax(0, 1fr) 300px; align-items: start; }
  .start { display: grid; gap: 12px; justify-items: start; }
  .cigar { display: flex; gap: 14px; align-items: center; margin-bottom: 12px; }
  .cigar img { width: 72px; height: 72px; object-fit: contain; border-radius: 10px; }
  .board { display: grid; gap: 20px; grid-template-columns: minmax(260px, 340px) 1fr; align-items: start; }
  .sliders { display: grid; gap: 8px 18px; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); }
  .slider span { display: flex; align-items: center; gap: 6px; color: var(--ink); }
  .slider strong { margin-left: auto; }
  .slider i { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }
  input[type='range'] { padding: 0; width: 100%; }
  .actions { margin-top: 14px; }
  button.small { padding: 4px 10px; font-size: 0.85rem; }
  .score { display: flex; gap: 18px; align-items: center; margin-bottom: 14px; }
  .big { font-family: Georgia, serif; font-size: 3rem; line-height: 1; color: var(--accent); }
  .big span { font-size: 1rem; color: var(--ink-soft); }
  .record { background: var(--accent); color: var(--accent-ink); margin-left: 6px; }
  .legend { text-align: center; }
  .diffs th { width: auto; }
  .diffs td, .diffs th { padding: 4px 8px; }
  .good { color: var(--ok); font-weight: 600; }
  .mid { color: var(--warn); font-weight: 600; }
  .bad { color: var(--bad); font-weight: 600; }
  .stats h3 { font-size: 1rem; margin-top: 16px; }
  .kpis { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; text-align: center; }
  .kpis strong { display: block; font-size: 1.4rem; font-family: Georgia, serif; }
  .kpis span { font-size: 0.78rem; color: var(--ink-soft); }
  .tend, .recent { list-style: none; padding: 0; margin: 0; display: grid; gap: 6px; font-size: 0.9rem; }
  .recent li { display: flex; justify-content: space-between; gap: 8px; }
  .recent span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  @media (max-width: 900px) {
    .layout { grid-template-columns: 1fr; }
    .board { grid-template-columns: 1fr; justify-items: center; }
    .sliders { width: 100%; }
  }
</style>
