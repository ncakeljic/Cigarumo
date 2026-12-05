<script>
  import { onMount } from 'svelte';
  import { goto } from '$app/navigation';
  import { page } from '$app/state';
  import { api, euro } from '$lib/api.js';
  import { settings, saveSettings } from '$lib/settings.js';
  import CigarCard from '$lib/CigarCard.svelte';
  import SeriesCard from '$lib/SeriesCard.svelte';
  import CigarDetail from '$lib/CigarDetail.svelte';

  const WIDE = '(min-width: 1100px)';

  let cigars = $state([]);
  let wishCount = $state(0);
  let loading = $state(true);
  let error = $state('');
  let q = $state('');
  let selected = $state([]);
  let sort = $state(pref('sort', 'name'));
  let desc = $state(pref('desc', 'false') === 'true');
  let groupBy = $state(pref('group', ''));
  let showFilters = $state(false);
  // aktive Filter: { gruppe: [werte] } – innerhalb einer Gruppe ODER, zwischen Gruppen UND
  let active = $state({});
  let expanded = $state({});
  const CHIP_LIMIT = 10;

  function pref(key, fallback) {
    try {
      return localStorage.getItem(`cigarumo.${key}`) ?? fallback;
    } catch {
      return fallback;
    }
  }
  function save(key, value) {
    try {
      localStorage.setItem(`cigarumo.${key}`, String(value));
    } catch {}
  }
  $effect(() => save('sort', sort));
  $effect(() => save('desc', desc));
  $effect(() => save('group', groupBy));

  async function load() {
    try {
      const all = await api.get('/cigars');
      wishCount = all.filter((c) => c.wish).length;
      cigars = all.filter((c) => !c.wish_only); // nur gemerkte Zigarren gehören nicht zur Sammlung
    } catch (e) {
      error = e.message;
    } finally {
      loading = false;
    }
  }
  onMount(load);

  // ---------------------------------------------------------------- Sortierung
  const SORTS = {
    name: { label: 'Name', key: (c) => c.name.toLowerCase(), dir: ['A–Z', 'Z–A'] },
    price: { label: 'Preis', key: (c) => c.price, dir: ['günstig zuerst', 'teuer zuerst'] },
    rating: { label: 'Meine Note', key: (c) => c.my_rating, dir: ['beste zuerst', 'schwächste zuerst'], invert: true },
    strength: { label: 'Stärke', key: (c) => c.strength, dir: ['stärkste zuerst', 'mildeste zuerst'], invert: true },
    recent: { label: 'Zuletzt geraucht', key: (c) => c.last_smoked, dir: ['neueste zuerst', 'älteste zuerst'], invert: true },
    stock: { label: 'Bestand', key: (c) => c.stock || null, dir: ['meiste zuerst', 'wenigste zuerst'], invert: true }
  };
  function compare(a, b) {
    const s = SORTS[sort] ?? SORTS.name;
    const ka = s.key(a), kb = s.key(b);
    if (ka == null && kb == null) return a.name.localeCompare(b.name);
    if (ka == null) return 1;
    if (kb == null) return -1;
    let r = typeof ka === 'string' ? ka.localeCompare(kb) : ka - kb;
    if (s.invert) r = -r;
    return desc ? -r : r;
  }

  // ---------------------------------------------------------------- Filter
  const strengthBucket = (v) => (v == null ? null : v <= 3 ? 'mild' : v <= 5 ? 'mittel' : 'kräftig');
  const FILTERS = [
    { key: 'status', label: 'Status', values: (c) => [c.stock > 0 && 'im Humidor', c.wish && 'Wunschliste', !c.sessions && 'nie geraucht', c.sessions && 'schon geraucht'] },
    { key: 'strength', label: 'Stärke', values: (c) => [strengthBucket(c.strength)], order: ['mild', 'mittel', 'kräftig'] },
    { key: 'country', label: 'Land', values: (c) => [c.country] },
    { key: 'wrapper', label: 'Deckblatt', values: (c) => [c.wrapper] },
    { key: 'format', label: 'Format', values: (c) => [c.format] }
  ];
  const valuesOf = (f, c) => f.values(c).filter(Boolean);

  // Optionen mit Anzahl, nach Häufigkeit
  const options = $derived(
    Object.fromEntries(
      FILTERS.map((f) => {
        const counts = {};
        for (const c of cigars) for (const v of valuesOf(f, c)) counts[v] = (counts[v] ?? 0) + 1;
        let list = Object.entries(counts).sort((a, b) => b[1] - a[1]);
        if (f.order) list = f.order.filter((o) => counts[o]).map((o) => [o, counts[o]]);
        return [f.key, list];
      })
    )
  );
  const activeCount = $derived(Object.values(active).reduce((n, l) => n + l.length, 0));

  function toggleFilter(key, value) {
    const cur = active[key] ?? [];
    active = { ...active, [key]: cur.includes(value) ? cur.filter((v) => v !== value) : [...cur, value] };
  }
  const isOn = (key, value) => (active[key] ?? []).includes(value);

  const shown = $derived(
    cigars
      .filter((c) =>
        FILTERS.every((f) => {
          const want = active[f.key] ?? [];
          return !want.length || valuesOf(f, c).some((v) => want.includes(v));
        })
      )
      .filter((c) => {
        const hay = `${c.name} ${c.brand} ${c.series} ${c.format} ${c.country} ${c.wrapper}`.toLowerCase();
        return q.toLowerCase().split(/\s+/).every((t) => hay.includes(t));
      })
      .sort(compare)
  );

  // ---------------------------------------------------------------- Formate einer Serie zusammenfassen
  // Nur in der normalen Ansicht – bei einer Suche oder „nach Format“ bleiben die Formate einzeln.
  const mergeSeries = $derived(!q.trim() && groupBy !== 'format');
  const entries = $derived.by(() => {
    if (!mergeSeries) return shown.map((c) => ({ kind: 'single', key: `c${c.id}`, c, rep: c }));
    const bySeries = new Map();
    for (const c of shown) {
      const k = c.series_id != null ? `s${c.series_id}` : `c${c.id}`;
      if (!bySeries.has(k)) bySeries.set(k, []);
      bySeries.get(k).push(c);
    }
    const out = [];
    for (const [key, members] of bySeries) {
      if (members.length === 1) {
        out.push({ kind: 'single', key: `c${members[0].id}`, c: members[0], rep: members[0] });
        continue;
      }
      const vals = (f) => members.map(f).filter((v) => v != null);
      const strengths = vals((m) => m.strength);
      const rep = {
        ...members[0],
        name: `${members[0].brand ?? ''} ${members[0].series ?? ''}`.trim(),
        price: vals((m) => m.price).length ? Math.min(...vals((m) => m.price)) : null,
        my_rating: vals((m) => m.my_rating).length ? Math.max(...vals((m) => m.my_rating)) : null,
        strength: strengths.length ? Math.round(strengths.reduce((a, b) => a + b, 0) / strengths.length) : null,
        last_smoked: vals((m) => m.last_smoked).sort().at(-1) ?? null,
        stock: members.reduce((n, m) => n + (m.stock || 0), 0)
      };
      out.push({ kind: 'series', key, members, rep });
    }
    return out.sort((a, b) => compare(a.rep, b.rep));
  });

  // ---------------------------------------------------------------- Gruppen
  const GROUPS = { brand: 'Marke', country: 'Land', wrapper: 'Deckblatt', format: 'Format' };
  const groups = $derived.by(() => {
    if (!groupBy) return [{ name: null, items: entries }];
    const map = new Map();
    for (const e of entries) {
      const c = e.rep;
      const k = c[groupBy] || 'ohne Angabe';
      if (!map.has(k)) map.set(k, []);
      map.get(k).push(e);
    }
    return [...map.entries()].sort((a, b) => a[0].localeCompare(b[0])).map(([name, items]) => ({ name, items }));
  });

  // ---------------------------------------------------------------- Humidor
  const humidor = $derived.by(() => {
    const inStock = cigars.filter((c) => c.stock > 0);
    const pieces = inStock.reduce((n, c) => n + c.stock, 0);
    const value = inStock.reduce((n, c) => n + c.stock * (c.price ?? 0), 0);
    const paid = inStock.reduce((n, c) => n + c.stock * (c.purchase_price ?? c.price ?? 0), 0);
    return { pieces, kinds: inStock.length, value, paid };
  });

  const pending = $derived(cigars.filter((c) => c.pending).length);

  // ---------------------------------------------------------------- Seitenleiste
  const openId = $derived(page.url.searchParams.get('c'));
  function openCigar(e, id) {
    if (!window.matchMedia(WIDE).matches) return;
    e.preventDefault();
    goto(`/?c=${id}`, { replaceState: !!openId, noScroll: true, keepFocus: true });
  }
  function closePanel() {
    goto('/', { replaceState: true, noScroll: true, keepFocus: true });
  }
  function toggleSelect(id) {
    selected = selected.includes(id) ? selected.filter((x) => x !== id) : [...selected, id].slice(-4);
  }
</script>

{#snippet entry(e)}
  {#if e.kind === 'series'}
    <SeriesCard g={e} preview={$settings.preview} {openId} {selected} onopen={openCigar} onselect={toggleSelect} />
  {:else}
    <CigarCard c={e.c} preview={$settings.preview} open={String(e.c.id) === openId}
      selected={selected.includes(e.c.id)} onopen={openCigar} onselect={toggleSelect} />
  {/if}
{/snippet}

<div class="layout" class:split={openId}>
  <div class="library">
    <div class="row head">
      <h1>Sammlung <span class="muted small">{cigars.length} Zigarren{mergeSeries && entries.length < shown.length ? ` · ${entries.length} Einträge` : ''}</span></h1>
      <div class="row">
        {#if wishCount}<a class="btn ghost" href="/wunschliste">☆ Wunschliste ({wishCount})</a>{/if}
        <a class="btn ghost" href="/add?sampler=1">+ Sampler</a>
        <a class="btn" href="/add">+ Zigarre</a>
      </div>
    </div>

    {#if humidor.pieces}
      <button class="humidor" onclick={() => toggleFilter('status', 'im Humidor')} title="Nur Humidor anzeigen">
        <strong>Humidor:</strong> {humidor.pieces} Stück ({humidor.kinds} Sorten) ·
        Wert heute <strong>{euro(humidor.value)}</strong>
        {#if Math.abs(humidor.paid - humidor.value) >= 0.01}<span class="muted">· bezahlt {euro(humidor.paid)}</span>{/if}
      </button>
    {/if}

    <div class="row filters">
      <input class="search" placeholder="Suchen …" bind:value={q} />
      <button class="ghost" class:on={showFilters || activeCount} onclick={() => (showFilters = !showFilters)}>
        Filter{activeCount ? ` (${activeCount})` : ''}
      </button>
      <label class="inline">
        <span class="lbl">Sortieren</span>
        <select bind:value={sort}>
          {#each Object.entries(SORTS) as [k, s]}<option value={k}>{s.label}</option>{/each}
        </select>
      </label>
      <button class="ghost dir" onclick={() => (desc = !desc)} title="Reihenfolge umkehren">
        {desc ? '↑' : '↓'} {SORTS[sort]?.dir[desc ? 1 : 0]}
      </button>
      <label class="inline">
        <span class="lbl">Gruppieren</span>
        <select bind:value={groupBy}>
          <option value="">nicht gruppieren</option>
          {#each Object.entries(GROUPS) as [k, l]}<option value={k}>nach {l}</option>{/each}
        </select>
      </label>
      <label class="inline">
        <span class="lbl">Vorschau</span>
        <select value={$settings.preview} onchange={(e) => saveSettings({ preview: e.currentTarget.value })}>
          <option value="dynamic">Dynamisch (Bild, Aroma beim Drüberfahren)</option>
          <option value="aroma">Aromadiagramm</option>
          <option value="image">Zigarrenbild</option>
        </select>
      </label>
      {#if selected.length >= 2}
        <button onclick={() => goto(`/compare?ids=${selected.join(',')}`)}>{selected.length} vergleichen</button>
      {/if}
    </div>

    {#if showFilters}
      <div class="card chips-panel">
        {#each FILTERS as f}
          {#if options[f.key].length}
            <div class="chip-group">
              <span class="muted small">{f.label}</span>
              <div class="chips">
                {#each expanded[f.key] ? options[f.key] : options[f.key].slice(0, CHIP_LIMIT) as [v, n]}
                  <button class="fchip" class:on={isOn(f.key, v)} onclick={() => toggleFilter(f.key, v)}>{v} <span>{n}</span></button>
                {/each}
                {#if options[f.key].length > CHIP_LIMIT}
                  <button class="fchip more" onclick={() => (expanded = { ...expanded, [f.key]: !expanded[f.key] })}>
                    {expanded[f.key] ? 'weniger' : `+ ${options[f.key].length - CHIP_LIMIT} weitere`}
                  </button>
                {/if}
              </div>
            </div>
          {/if}
        {/each}
      </div>
    {/if}
    {#if activeCount}
      <div class="row active-chips">
        {#each FILTERS as f}
          {#each active[f.key] ?? [] as v}
            <button class="fchip on" onclick={() => toggleFilter(f.key, v)}>{v} ×</button>
          {/each}
        {/each}
        <button class="ghost small" onclick={() => (active = {})}>alle zurücksetzen</button>
        <span class="muted small">{shown.length} von {cigars.length}</span>
      </div>
    {/if}

    {#if pending}
      <p class="muted small">{pending} Zigarren werden im Hintergrund mit cigarworld-Daten ergänzt (Bild, Fakten, aktueller Preis). Seite später neu laden.</p>
    {/if}

    {#if loading}
      <p class="muted">Lade …</p>
    {:else if error}
      <p class="error">{error}</p>
    {:else if cigars.length === 0}
      <div class="card empty">
        <h2>Noch leer</h2>
        <p>Füge Deine erste Zigarre über die Suche oder einen cigarworld-Link hinzu.</p>
        <a class="btn" href="/add">Zigarre hinzufügen</a>
      </div>
    {:else}
      {#each groups as g (g.name)}
        {#if g.name}
          <details open class="group">
            <summary><h2>{g.name} <span class="muted small">{g.items.length}</span></h2></summary>
            <div class="list">
              {#each g.items as e (e.key)}{@render entry(e)}{/each}
            </div>
          </details>
        {:else}
          <div class="list">
            {#each g.items as e (e.key)}{@render entry(e)}{/each}
          </div>
        {/if}
      {/each}
      {#if !shown.length}<p class="muted">Keine Zigarre passt zu Suche und Filtern.</p>{/if}
    {/if}
  </div>

  {#if openId}
    <aside class="panel card">
      <CigarDetail id={openId} onclose={closePanel} onchange={load} />
    </aside>
  {/if}
</div>

<style>
  .layout { max-width: 1100px; margin: 0 auto; }
  .layout.split {
    max-width: 1700px; display: grid; gap: 20px; align-items: start;
    grid-template-columns: minmax(360px, 1fr) minmax(520px, 1.15fr);
  }
  .panel { position: sticky; top: 68px; max-height: calc(100vh - 84px); overflow-y: auto; padding: 16px 20px; }
  .panel :global(.top img) { width: 120px; height: 120px; }
  .head { justify-content: space-between; }
  .humidor {
    display: block; width: 100%; text-align: left; margin: 0 0 12px; background: var(--card); color: var(--ink);
    border: 1px solid var(--line); border-left: 4px solid var(--accent); padding: 10px 14px;
  }
  .filters { margin-bottom: 12px; }
  .search { flex: 1; min-width: 180px; }
  .inline { display: flex; flex-direction: row; align-items: center; gap: 6px; }
  .dir { white-space: nowrap; }
  button.on { background: var(--accent); color: var(--accent-ink); }
  .chips-panel { display: grid; gap: 12px; margin-bottom: 12px; }
  .chip-group { display: grid; gap: 6px; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; }
  .fchip {
    background: var(--bg); color: var(--ink); border: 1px solid var(--line); border-radius: 999px;
    padding: 4px 10px; font-size: 0.85rem;
  }
  .fchip span { color: var(--ink-soft); font-size: 0.75rem; margin-left: 2px; }
  .fchip.on { background: var(--accent); border-color: var(--accent); color: var(--accent-ink); }
  .fchip.on span { color: inherit; }
  .fchip.more { border-style: dashed; color: var(--ink-soft); }
  .active-chips { margin-bottom: 12px; }
  .small { padding: 4px 8px; }
  .list { display: grid; gap: 12px; grid-template-columns: repeat(auto-fill, minmax(330px, 1fr)); align-items: start; }
  .group { margin-bottom: 16px; }
  .group summary { cursor: pointer; list-style: none; padding: 6px 0; }
  .group summary::-webkit-details-marker { display: none; }
  .group summary h2 { display: inline; }
  .group summary::before { content: '▾ '; color: var(--ink-soft); }
  .group:not([open]) summary::before { content: '▸ '; }
  .empty { text-align: center; padding: 32px; }
  @media (max-width: 700px) {
    .lbl { display: none; }
    .list { grid-template-columns: 1fr; }
    .head .btn { padding: 6px 10px; }
  }
</style>
