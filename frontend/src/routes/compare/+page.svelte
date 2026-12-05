<script>
  import { onMount } from 'svelte';
  import { page } from '$app/state';
  import { goto } from '$app/navigation';
  import { api, euro, AROMAS, COMPARE_COLORS } from '$lib/api.js';
  import AromaRose from '$lib/AromaRose.svelte';
  import PropBars from '$lib/PropBars.svelte';

  let all = $state([]);
  let items = $state([]);

  const ids = $derived((page.url.searchParams.get('ids') ?? '').split(',').filter(Boolean).map(Number));

  onMount(async () => {
    all = await api.get('/cigars');
  });

  $effect(() => {
    const wanted = ids;
    Promise.all(wanted.map((id) => api.get(`/cigars/${id}`))).then((r) => (items = r));
  });

  function setIds(next) {
    goto(`/compare?ids=${next.join(',')}`, { replaceState: true, keepFocus: true });
  }
</script>

<div class="page">
<h1>Vergleich</h1>

<div class="row picker">
  {#each items as it, i (it.id)}
    <span class="chip" style="background:{COMPARE_COLORS[i]}22; border:1px solid {COMPARE_COLORS[i]}">
      {it.name}
      <button class="x" onclick={() => setIds(ids.filter((x) => x !== it.id))}>×</button>
    </span>
  {/each}
  {#if ids.length < 4}
    <select onchange={(e) => { if (e.currentTarget.value) setIds([...ids, Number(e.currentTarget.value)]); e.currentTarget.value = ''; }}>
      <option value="">+ Zigarre hinzufügen …</option>
      {#each all.filter((c) => !ids.includes(c.id)) as c}<option value={c.id}>{c.name}</option>{/each}
    </select>
  {/if}
</div>

{#if items.length}
  <div class="cols">
    <div class="card">
      <h2>Aromen</h2>
      <AromaRose mode="outline" profiles={items.map((it, i) => ({ values: it.snapshot?.aromas, color: COMPARE_COLORS[i] }))} size={340} />
    </div>
    <div class="card">
      <h2>Eigenschaften</h2>
      <PropBars rows={items.map((it, i) => ({ values: it.snapshot?.props, color: COMPARE_COLORS[i], label: it.name }))} />
    </div>
  </div>

  <div class="card table">
    <table>
      <thead><tr><th></th>{#each items as it, i}<th style="color:{COMPARE_COLORS[i]}">{it.name}</th>{/each}</tr></thead>
      <tbody>
        <tr><th>Preis</th>{#each items as it}<td>{euro(it.snapshot?.price_single)}</td>{/each}</tr>
        <tr><th>Meine Note</th>{#each items as it}<td>{it.my_rating ?? '–'}</td>{/each}</tr>
        <tr><th>Format</th>{#each items as it}<td>{it.format} · {it.ring_gauge} × {it.length_cm} cm</td>{/each}</tr>
        <tr><th>Deckblatt</th>{#each items as it}<td>{[it.cigar.wrapper_country, it.cigar.wrapper_property].filter(Boolean).join(', ')}</td>{/each}</tr>
        <tr><th>Einlage</th>{#each items as it}<td>{it.cigar.filler_country ?? '–'}</td>{/each}</tr>
        {#each AROMAS as a}
          <tr><th>{a.label}</th>{#each items as it}<td>{it.snapshot?.aromas?.[a.key] ?? '–'}</td>{/each}</tr>
        {/each}
      </tbody>
    </table>
  </div>
{:else}
  <p class="muted">Wähle oben bis zu vier Zigarren aus – oder markiere sie in der Sammlung.</p>
{/if}
</div>

<style>
  .picker { margin-bottom: 16px; }
  .x { background: none; border: none; color: var(--ink); padding: 0 0 0 6px; }
  .cols { display: grid; gap: 16px; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); margin-bottom: 16px; }
  .table { overflow-x: auto; }
  th { width: auto; }
</style>
