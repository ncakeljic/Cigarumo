<script>
  import { onMount } from 'svelte';
  import { goto } from '$app/navigation';
  import { api, euro, dominantAromas } from '$lib/api.js';
  import AromaRose from '$lib/AromaRose.svelte';

  let cigars = $state([]);
  let loading = $state(true);
  let error = $state('');
  let q = $state('');
  let sort = $state('name');
  let onlyStock = $state(false);
  let selected = $state([]);
  let preview = $state(loadPref());

  // Vorschau-Wahl im Browser merken (falls möglich)
  function loadPref() {
    try {
      return localStorage.getItem('cigarumo.preview') === 'image' ? 'image' : 'aroma';
    } catch {
      return 'aroma';
    }
  }
  function setPreview(v) {
    preview = v;
    try {
      localStorage.setItem('cigarumo.preview', v);
    } catch {}
  }
  const pending = $derived(cigars.filter((c) => c.pending).length);

  onMount(async () => {
    try {
      cigars = await api.get('/cigars');
    } catch (e) {
      error = e.message;
    } finally {
      loading = false;
    }
  });

  const sorters = {
    name: (a, b) => a.name.localeCompare(b.name),
    rating: (a, b) => (b.my_rating ?? -1) - (a.my_rating ?? -1),
    price: (a, b) => (a.price ?? 999) - (b.price ?? 999),
    strength: (a, b) => (b.strength ?? -1) - (a.strength ?? -1),
    recent: (a, b) => String(b.last_smoked ?? '').localeCompare(String(a.last_smoked ?? ''))
  };

  const shown = $derived(
    cigars
      .filter((c) => !onlyStock || c.stock > 0)
      .filter((c) => {
        const hay = `${c.name} ${c.brand} ${c.series} ${c.format} ${c.country}`.toLowerCase();
        return q.toLowerCase().split(/\s+/).every((t) => hay.includes(t));
      })
      .sort(sorters[sort])
  );

  function toggle(id) {
    selected = selected.includes(id) ? selected.filter((x) => x !== id) : [...selected, id].slice(-4);
  }
</script>

<div class="row head">
  <h1>Sammlung <span class="muted small">{cigars.length} Zigarren</span></h1>
  <a class="btn" href="/add">+ Zigarre</a>
</div>

<div class="row filters">
  <input placeholder="Suchen …" bind:value={q} />
  <select bind:value={sort}>
    <option value="name">Name</option>
    <option value="rating">Meine Note</option>
    <option value="price">Preis</option>
    <option value="strength">Stärke</option>
    <option value="recent">Zuletzt geraucht</option>
  </select>
  <label class="check"><input type="checkbox" bind:checked={onlyStock} /> nur im Humidor</label>
  <div class="toggle" role="group" aria-label="Vorschau">
    <button class:on={preview === 'aroma'} onclick={() => setPreview('aroma')}>Aroma</button>
    <button class:on={preview === 'image'} onclick={() => setPreview('image')}>Bild</button>
  </div>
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
      <div class="card item" class:sel={selected.includes(c.id)}>
        <a class="rose" href="/cigar/{c.id}">
          {#if preview === 'image' && c.image}
            <img class="thumb" src={c.image} alt={c.name} loading="lazy" />
          {:else if preview === 'image'}
            <div class="noaroma muted small">kein Bild</div>
          {:else if c.aromas}
            <AromaRose profiles={[{ values: c.aromas }]} size={110} labels={false} />
          {:else}
            <div class="noaroma muted small">kein Aromaprofil</div>
          {/if}
        </a>
        <div class="info">
          <a class="name" href="/cigar/{c.id}">{c.series && c.series !== c.brand ? `${c.brand} ${c.series}` : c.brand}</a>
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

<style>
  .head { justify-content: space-between; }
  .filters { margin-bottom: 16px; }
  .filters input:not([type]) { flex: 1; min-width: 180px; }
  .check { display: flex; flex-direction: row; align-items: center; gap: 6px; }
  .list { display: grid; gap: 12px; grid-template-columns: repeat(auto-fill, minmax(330px, 1fr)); }
  .item { display: grid; grid-template-columns: 110px 1fr auto; gap: 12px; align-items: center; padding: 10px; }
  .item.sel { border-color: var(--accent); }
  .name { font-weight: 600; color: var(--ink); text-decoration: none; font-size: 1.02rem; }
  .tags, .meta { margin-top: 6px; gap: 6px; }
  .noaroma { width: 110px; height: 110px; display: grid; place-items: center; text-align: center; border: 1px dashed var(--line); border-radius: 50%; }
  .pick { align-self: start; }
  .thumb { width: 110px; height: 110px; object-fit: contain; background: #fff; border-radius: 10px; display: block; }
  .toggle { display: inline-flex; border: 1px solid var(--accent); border-radius: 8px; overflow: hidden; }
  .toggle button { border: none; border-radius: 0; background: transparent; color: var(--accent); padding: 7px 12px; }
  .toggle button.on { background: var(--accent); color: var(--accent-ink); }
  .empty { text-align: center; padding: 32px; }
</style>
