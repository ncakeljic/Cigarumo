<script>
  import { onMount } from 'svelte';
  import { goto } from '$app/navigation';
  import { page } from '$app/state';
  import { api, euro, dominantAromas } from '$lib/api.js';
  import AromaRose from '$lib/AromaRose.svelte';
  import CigarDetail from '$lib/CigarDetail.svelte';

  const WIDE = '(min-width: 1100px)';

  let cigars = $state([]);
  let loading = $state(true);
  let error = $state('');
  let q = $state('');
  let onlyStock = $state(false);
  let selected = $state([]);
  let preview = $state(pref('preview', 'dynamic'));
  let sort = $state(pref('sort', 'name'));
  let desc = $state(pref('desc', 'false') === 'true');

  // Einstellungen im Browser merken (falls möglich)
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
  $effect(() => save('preview', preview));
  $effect(() => save('sort', sort));
  $effect(() => save('desc', desc));

  async function load() {
    try {
      cigars = await api.get('/cigars');
    } catch (e) {
      error = e.message;
    } finally {
      loading = false;
    }
  }
  onMount(load);

  // Sortierung: key liefert den Vergleichswert, leere Werte landen immer am Ende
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

  const shown = $derived(
    cigars
      .filter((c) => !onlyStock || c.stock > 0)
      .filter((c) => {
        const hay = `${c.name} ${c.brand} ${c.series} ${c.format} ${c.country}`.toLowerCase();
        return q.toLowerCase().split(/\s+/).every((t) => hay.includes(t));
      })
      .sort(compare)
  );
  const pending = $derived(cigars.filter((c) => c.pending).length);

  // Seitenleiste: ?c=<id> in der Adresse, nur auf großen Bildschirmen
  const openId = $derived(page.url.searchParams.get('c'));

  function openCigar(e, id) {
    if (!window.matchMedia(WIDE).matches) return; // kleine Bildschirme: normale Seite
    e.preventDefault();
    goto(`/?c=${id}`, { replaceState: !!openId, noScroll: true, keepFocus: true });
  }
  function closePanel() {
    goto('/', { replaceState: true, noScroll: true, keepFocus: true });
  }

  function toggle(id) {
    selected = selected.includes(id) ? selected.filter((x) => x !== id) : [...selected, id].slice(-4);
  }
</script>

<div class="layout" class:split={openId}>
  <div class="library">
    <div class="row head">
      <h1>Sammlung <span class="muted small">{cigars.length} Zigarren</span></h1>
      <div class="row">
        <a class="btn ghost" href="/add?sampler=1">+ Sampler</a>
        <a class="btn" href="/add">+ Zigarre</a>
      </div>
    </div>

    <div class="row filters">
      <input class="search" placeholder="Suchen …" bind:value={q} />
      <label class="inline">
        Sortieren
        <select bind:value={sort}>
          {#each Object.entries(SORTS) as [k, s]}<option value={k}>{s.label}</option>{/each}
        </select>
      </label>
      <button class="ghost dir" onclick={() => (desc = !desc)} title="Reihenfolge umkehren">
        {desc ? '↑' : '↓'} {SORTS[sort]?.dir[desc ? 1 : 0]}
      </button>
      <label class="inline">
        Vorschau
        <select bind:value={preview}>
          <option value="dynamic">Dynamisch (Bild, Aroma beim Drüberfahren)</option>
          <option value="aroma">Aromadiagramm</option>
          <option value="image">Zigarrenbild</option>
        </select>
      </label>
      <label class="check"><input type="checkbox" bind:checked={onlyStock} /> nur im Humidor</label>
      {#if selected.length >= 2}
        <button onclick={() => goto(`/compare?ids=${selected.join(',')}`)}>{selected.length} vergleichen</button>
      {/if}
    </div>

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
      <div class="list">
        {#each shown as c (c.id)}
          <div class="card item" class:sel={selected.includes(c.id)} class:open={String(c.id) === openId}>
            <a class="vis {preview}" class:hasimg={!!c.image} href="/cigar/{c.id}" onclick={(e) => openCigar(e, c.id)}>
              {#if preview !== 'aroma' && c.image}
                <img class="thumb" src={c.image} alt={c.name} loading="lazy" />
              {/if}
              {#if preview !== 'image' || !c.image}
                <div class="rose-layer">
                  {#if c.aromas}
                    <AromaRose profiles={[{ values: c.aromas }]} size={110} labels={false} />
                  {:else}
                    <div class="placeholder muted small">{preview === 'image' ? 'kein Bild' : 'kein Aromaprofil'}</div>
                  {/if}
                </div>
              {/if}
            </a>
            <div class="info">
              <a class="name" href="/cigar/{c.id}" onclick={(e) => openCigar(e, c.id)}>
                {c.series && c.series !== c.brand ? `${c.brand} ${c.series}` : c.brand}
              </a>
              <div class="muted small">
                {[c.format, c.ring_gauge && c.length_cm ? `${c.ring_gauge} × ${c.length_cm} cm` : null, c.country].filter(Boolean).join(' · ')}
              </div>
              <div class="row small tags">
                {#each dominantAromas(c.aromas) as a}<span class="chip" style="background:{a.color}33">{a.label}</span>{/each}
              </div>
              <div class="row small meta">
                <span>{euro(c.price)}</span>
                {#if c.my_rating}<span>★ {c.my_rating}/10</span>{/if}
                {#if c.sessions}<span class="muted">{c.sessions}× geraucht</span>{/if}
                {#if c.stock}<span class="chip">{c.stock} im Humidor</span>{/if}
                {#if c.wish}<span class="chip">Wunschliste</span>{/if}
              </div>
            </div>
            <label class="pick" title="Zum Vergleich auswählen">
              <input type="checkbox" checked={selected.includes(c.id)} onchange={() => toggle(c.id)} />
            </label>
          </div>
        {/each}
      </div>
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
  .panel {
    position: sticky; top: 68px; max-height: calc(100vh - 84px); overflow-y: auto; padding: 16px 20px;
  }
  .panel :global(.top img) { width: 120px; height: 120px; }
  .head { justify-content: space-between; }
  .filters { margin-bottom: 16px; }
  .search { flex: 1; min-width: 180px; }
  .inline { display: flex; flex-direction: row; align-items: center; gap: 6px; }
  .dir { white-space: nowrap; }
  .check { display: flex; flex-direction: row; align-items: center; gap: 6px; }
  .list { display: grid; gap: 12px; grid-template-columns: repeat(auto-fill, minmax(330px, 1fr)); }
  .item { display: grid; grid-template-columns: 110px 1fr auto; gap: 12px; align-items: center; padding: 10px; }
  .item.sel { border-color: var(--accent); }
  .item.open { border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent) inset; }
  .name { font-weight: 600; color: var(--ink); text-decoration: none; font-size: 1.02rem; }
  .tags, .meta { margin-top: 6px; gap: 6px; }
  .pick { align-self: start; }
  .empty { text-align: center; padding: 32px; }

  /* Vorschau: Bild und Aromarose liegen übereinander */
  .vis { position: relative; display: block; width: 110px; height: 110px; }
  .vis > * { position: absolute; inset: 0; transition: opacity 0.18s ease; }
  .thumb { width: 110px; height: 110px; object-fit: contain; background: #fff; border-radius: 10px; }
  .rose-layer { background: var(--card); border-radius: 10px; }
  .vis.dynamic.hasimg .rose-layer { opacity: 0; }
  .vis.dynamic.hasimg:hover .rose-layer, .vis.dynamic.hasimg:focus-visible .rose-layer { opacity: 1; }
  .vis.dynamic.hasimg:hover .thumb, .vis.dynamic.hasimg:focus-visible .thumb { opacity: 0; }
  .placeholder { width: 110px; height: 110px; display: grid; place-items: center; text-align: center; border: 1px dashed var(--line); border-radius: 50%; }
</style>
