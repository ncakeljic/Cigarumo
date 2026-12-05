<script>
  // Wunschliste: gemerkte Zigarren – auch solche, die (noch) nicht zur Sammlung gehören.
  import { onMount } from 'svelte';
  import { api, euro, CW } from '$lib/api.js';
  import AromaRose from '$lib/AromaRose.svelte';

  let items = $state([]);
  let loading = $state(true);
  let error = $state('');
  let q = $state('');
  let results = $state([]);
  let buying = $state(null);
  let qty = $state(1);
  let timer;

  async function load() {
    try {
      items = (await api.get('/cigars')).filter((c) => c.wish).sort((a, b) => a.name.localeCompare(b.name));
    } catch (e) {
      error = e.message;
    }
    loading = false;
  }
  onMount(load);

  function onSearch() {
    clearTimeout(timer);
    if (/cigarworld\.de\//i.test(q) || q.trim().length < 2) {
      results = [];
      return;
    }
    timer = setTimeout(async () => {
      const r = await api.get(`/catalog/search?q=${encodeURIComponent(q)}`).catch(() => []);
      results = r.filter((x) => !x.url.includes('/zigarren/sampler/')).slice(0, 12);
    }, 200);
  }

  async function remember(url) {
    error = '';
    try {
      await api.post('/wishlist', { url }, CW('Merke Zigarre und lade Daten von cigarworld …'));
      q = '';
      results = [];
      await load();
    } catch (e) {
      error = e.message;
    }
  }

  async function bought(c) {
    await api.put(`/cigars/${c.id}/humidor`, { quantity: (c.stock || 0) + (Number(qty) || 1), wish: false, purchase_price: c.purchase_price ?? c.price });
    buying = null;
    qty = 1;
    await load();
  }

  async function remove(c) {
    if (c.wish_only) {
      if (!confirm(`„${c.name}“ von der Wunschliste löschen? Sie war nur gemerkt und nicht in Deiner Sammlung.`)) return;
      await api.del(`/cigars/${c.id}`);
    } else {
      await api.put(`/cigars/${c.id}/humidor`, { wish: false });
    }
    await load();
  }

  const change = (c) => (c.price != null && c.price_first != null && c.price !== c.price_first ? c.price - c.price_first : null);
  const total = $derived(items.reduce((n, c) => n + (c.price ?? 0), 0));
</script>

<div class="page">
  <h1>Wunschliste <span class="muted small">{items.length}</span></h1>

  <div class="card grid">
    <label>
      Zigarre merken – auch ohne sie in die Sammlung aufzunehmen
      <input bind:value={q} oninput={onSearch} placeholder="Name suchen oder cigarworld-Link einfügen" />
    </label>
    {#if /cigarworld\.de\//i.test(q)}
      <div><button onclick={() => remember(q)}>Merken</button></div>
    {/if}
    {#if results.length}
      <div class="results">
        {#each results as r (r.variant_id)}
          <button class="ghost result" onclick={() => remember(r.url)}>
            <span>☆ {r.name}</span><span class="muted small">{r.known ? 'schon bekannt' : r.country}</span>
          </button>
        {/each}
      </div>
    {/if}
    {#if error}<p class="error">{error}</p>{/if}
  </div>

  {#if loading}
    <p class="muted">Lade …</p>
  {:else if !items.length}
    <p class="muted">Noch nichts gemerkt.</p>
  {:else}
    <p class="muted small">Alle zusammen (je 1 Stück): {euro(total)} · Preise werden jeden Montag aktualisiert.</p>
    <div class="list">
      {#each items as c (c.id)}
        {@const d = change(c)}
        <div class="card item">
          <a class="vis" href="/cigar/{c.id}">
            {#if c.image}<img class="product" src={c.image} alt="" />
            {:else if c.aromas}<AromaRose profiles={[{ values: c.aromas }]} size={72} labels={false} />
            {:else}<span class="ph"></span>{/if}
          </a>
          <div class="info">
            <a class="name" href="/cigar/{c.id}">{c.name}</a>
            <div class="row small">
              <strong>{euro(c.price)}</strong>
              {#if d != null}<span class:up={d > 0} class:down={d < 0}>{d > 0 ? '+' : ''}{euro(d)} seit gemerkt</span>{/if}
              {#if c.available === false}<span class="chip">ausverkauft</span>{/if}
              {#if c.pending}<span class="muted">Daten werden geladen</span>{/if}
              {#if c.wish_only}<span class="chip">nicht in Sammlung</span>{/if}
            </div>
            {#if buying === c.id}
              <div class="row buy">
                <label class="inline">Stück <input type="number" min="1" bind:value={qty} /></label>
                <button onclick={() => bought(c)}>In den Humidor</button>
                <button class="ghost" onclick={() => (buying = null)}>Abbrechen</button>
              </div>
            {:else}
              <div class="row actions">
                <button class="small" onclick={() => { buying = c.id; qty = 1; }}>Gekauft</button>
                <button class="ghost small" onclick={() => remove(c)}>Entfernen</button>
              </div>
            {/if}
          </div>
        </div>
      {/each}
    </div>
  {/if}
</div>

<style>
  .results { display: grid; gap: 6px; max-height: 320px; overflow-y: auto; }
  .result { display: flex; justify-content: space-between; gap: 12px; text-align: left; color: var(--ink); border-color: var(--line); }
  .list { display: grid; gap: 12px; grid-template-columns: repeat(auto-fill, minmax(330px, 1fr)); margin-top: 12px; }
  .item { display: grid; grid-template-columns: 72px 1fr; gap: 12px; align-items: center; padding: 10px; }
  .vis img, .ph { width: 72px; height: 72px; object-fit: contain; border-radius: 10px; display: block; }
  .ph { background: var(--line); }
  .name { font-weight: 600; color: var(--ink); text-decoration: none; }
  .row { margin-top: 4px; }
  .actions, .buy { margin-top: 8px; }
  .inline { display: flex; flex-direction: row; align-items: center; gap: 6px; }
  .inline input { width: 64px; }
  button.small { padding: 5px 10px; font-size: 0.85rem; }
  .up { color: var(--bad); }
  .down { color: var(--ok); }
  @media (max-width: 700px) { .list { grid-template-columns: 1fr; } }
</style>
