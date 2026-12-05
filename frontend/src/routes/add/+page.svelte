<script>
  import { onMount } from 'svelte';
  import { goto } from '$app/navigation';
  import { page } from '$app/state';
  import { api, CW } from '$lib/api.js';
  import SamplerImport from '$lib/SamplerImport.svelte';
  import AromaRose from '$lib/AromaRose.svelte';

  let q = $state('');
  let results = $state([]);
  let variants = $state(null);
  let busy = $state(false);
  let error = $state('');
  let status = $state(null);
  let sampler = $state(null);
  const samplerMode = $derived(page.url.searchParams.has('sampler'));
  let timer;

  let recent = $state([]);

  onMount(async () => {
    status = await api.get('/catalog/status').catch(() => null);
    const all = await api.get('/cigars').catch(() => []);
    recent = all
      .filter((c) => c.created_at)
      .sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)) || b.id - a.id)
      .slice(0, 10);
  });

  const fmtDate = (x) => new Date(x).toLocaleDateString('de-DE', { day: '2-digit', month: '2-digit', year: 'numeric' });

  const isUrl = $derived(/cigarworld\.de\//i.test(q));

  function onInput() {
    error = '';
    variants = null;
    sampler = null;
    clearTimeout(timer);
    if (isUrl || q.trim().length < 2) {
      results = [];
      return;
    }
    timer = setTimeout(async () => {
      const kind = samplerMode ? '&kind=sampler' : '';
      results = await api.get(`/catalog/search?q=${encodeURIComponent(q)}${kind}`).catch(() => []);
    }, 200);
  }

  async function add(url) {
    busy = true;
    error = '';
    try {
      const res = await api.post('/resolve', { url }, CW('Lese Seite von cigarworld …'));
      if (res.kind === 'series') {
        variants = res.variants;
        busy = false;
        return;
      }
      if (res.kind === 'sampler') {
        sampler = res.sampler;
        results = [];
        busy = false;
        return;
      }
      const { id } = await api.post('/cigars', { url: res.url }, CW('Lade Zigarre, Bild und Aromen von cigarworld …'));
      goto(`/cigar/${id}`);
    } catch (e) {
      error = e.message;
      busy = false;
    }
  }

  let wished = $state('');
  async function wish(url) {
    busy = true;
    error = '';
    try {
      const r = await api.post('/wishlist', { url }, CW('Merke Zigarre und lade Daten von cigarworld …'));
      wished = r.name;
    } catch (e) {
      error = e.message;
    }
    busy = false;
  }

  async function refreshCatalog() {
    busy = true;
    try {
      await api.post('/catalog/refresh', {}, CW('Lade Suchindex von cigarworld …'));
      status = await api.get('/catalog/status');
    } catch (e) {
      error = e.message;
    }
    busy = false;
  }
</script>

<div class="page">
<h1>{samplerMode ? 'Sampler hinzufügen' : 'Zigarre hinzufügen'}</h1>

{#if sampler}
  <SamplerImport {sampler} oncancel={() => (sampler = null)} />
{:else}
<div class="card grid">
  {#if samplerMode}
    <p class="muted small">
      Alle Zigarren aus dem Sampler kommen in Deine Sammlung und in den Humidor. Ausgetauschte Zigarren,
      die in der Beschreibung genannt sind, werden erkannt.
    </p>
  {/if}
  <label>
    {samplerMode ? 'Sampler suchen oder Link einfügen' : 'Name suchen oder cigarworld-Link einfügen (auch Sampler)'}
    <!-- svelte-ignore a11y_autofocus -->
    <input bind:value={q} oninput={onInput} placeholder={samplerMode ? 'z. B. format sampler robusto' : 'z. B. edge maduro toro'} autofocus />
  </label>

  {#if isUrl}
    <div><button disabled={busy} onclick={() => add(q)}>{busy ? 'Lade von cigarworld …' : 'Übernehmen'}</button></div>
  {/if}

  {#if busy && !isUrl}<p class="muted">Lade von cigarworld … (das dauert ein paar Sekunden)</p>{/if}
  {#if error}<p class="error">{error}</p>{/if}
  {#if wished}<p class="small">☆ „{wished}“ ist auf der <a href="/wunschliste">Wunschliste</a>.</p>{/if}

  {#if variants}
    <div>
      <h2>Welches Format?</h2>
      <div class="results">
        {#each variants as v}
          <button class="ghost result" disabled={busy} onclick={() => add(v.url)}>{v.name ?? v.url}</button>
        {/each}
      </div>
    </div>
  {:else if results.length}
    <div class="results">
      {#each results as r (r.variant_id)}
        <div class="resrow">
          <button class="ghost result" disabled={busy} onclick={() => add(r.url)}>
            <span>{r.name}</span>
            <span class="muted small">{r.country === 'Sampler' ? 'Sampler' : r.country}{r.known ? ' · schon in der Sammlung' : ''}</span>
          </button>
          {#if !samplerMode && r.country !== 'Sampler'}
            <button class="ghost star" disabled={busy} title="Nur merken (Wunschliste)" onclick={() => wish(r.url)}>☆</button>
          {/if}
        </div>
      {/each}
    </div>
  {:else if q.length >= 2 && !isUrl}
    <p class="muted small">Keine Treffer. Tipp: Du kannst auch direkt den Link von cigarworld.de einfügen.</p>
  {/if}
</div>

{/if}

{#if recent.length && !sampler}
  <section class="card recent">
    <h2>Zuletzt hinzugefügt</h2>
    <ul>
      {#each recent as c (c.id)}
        <li>
          <a href="/cigar/{c.id}">
            {#if c.image}
              <img class="product" src={c.image} alt="" loading="lazy" />
            {:else if c.aromas}
              <AromaRose profiles={[{ values: c.aromas }]} size={44} labels={false} />
            {:else}
              <span class="ph"></span>
            {/if}
            <span class="nm">{c.name}</span>
          </a>
          <span class="muted small">
            {fmtDate(c.created_at)}{c.stock ? ` · ${c.stock} im Humidor` : ''}{c.pending ? ' · Daten werden geladen' : ''}
          </span>
        </li>
      {/each}
    </ul>
  </section>
{/if}

<p class="muted small catalog">
  {#if status?.entries}
    Suchindex: {status.entries.toLocaleString('de-DE')} Formate, Stand {status.updated?.slice(0, 10)}.
  {:else}
    Der Suchindex wird gerade aufgebaut oder ist leer.
  {/if}
  <button class="ghost" disabled={busy} onclick={refreshCatalog}>Jetzt aktualisieren</button>
</p>
</div>

<style>
  .results { display: grid; gap: 6px; }
  .resrow { display: grid; grid-template-columns: 1fr auto; gap: 6px; }
  .star { font-size: 1.1rem; padding: 4px 12px; }
  .result { display: flex; justify-content: space-between; gap: 12px; text-align: left; color: var(--ink); border-color: var(--line); }
  .recent { margin-top: 16px; }
  .recent ul { list-style: none; margin: 0; padding: 0; display: grid; }
  .recent li { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 6px 0; border-top: 1px solid var(--line); }
  .recent a { display: flex; align-items: center; gap: 10px; color: var(--ink); text-decoration: none; min-width: 0; }
  .recent img, .ph { width: 44px; height: 44px; object-fit: contain; border-radius: 8px; flex: none; }
  .ph { background: var(--line); }
  .nm { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .catalog { margin-top: 16px; display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
</style>
