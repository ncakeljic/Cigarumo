<script>
  // Vorschau eines Samplers: pro Zigarre Original oder Ersatz wählen, Zuordnung prüfen, übernehmen.
  import { untrack } from 'svelte';
  import { api, euro, CW } from './api.js';

  let { sampler, oncancel } = $props();

  // Arbeitskopie je Eintrag
  let rows = $state(
    untrack(() => sampler.items).map((it) => ({
      ...it,
      include: true,
      use: it.use,
      quantity: it.quantity ?? 1,
      urls: { original: it.original?.url ?? '', replacement: it.replacement?.url ?? '' }
    }))
  );
  let busy = $state(false);
  let results = $state(null);
  let error = $state('');

  const side = (r) => (r.use === 'replacement' ? r.replacement : r.original);
  const chosenUrl = (r) => r.urls[r.use];
  const chosenName = (r) => (r.use === 'replacement' ? r.replacement_name : r.listed_name);
  const chosenPrice = (r) => (r.use === 'replacement' ? r.replacement_price : r.listed_price);
  const ready = $derived(rows.filter((r) => r.include && chosenUrl(r)));
  const missing = $derived(rows.filter((r) => r.include && !chosenUrl(r)));
  const replaced = $derived(rows.filter((r) => r.replacement).length);

  async function submit() {
    busy = true;
    error = '';
    try {
      const res = await api.post('/sampler/import', {
        name: sampler.name,
        url: sampler.url,
        price: sampler.price,
        items: rows
          .filter((r) => r.include)
          .map((r) => ({ url: chosenUrl(r) || null, name: chosenName(r), quantity: Number(r.quantity) || 1, price: chosenPrice(r) }))
      }, CW(`Übernehme ${ready.length} Zigarren aus dem Sampler …`));
      results = res.results;
    } catch (e) {
      error = e.message;
    }
    busy = false;
  }
</script>

{#if results}
  <div class="card grid">
    <h2>Sampler übernommen</h2>
    <ul class="results">
      {#each results as r}
        <li>
          {#if r.cigar_id}<a href="/cigar/{r.cigar_id}">{r.name}</a>{:else}{r.name}{/if}
          <span class="chip">{r.status}</span>
          {#if r.quantity}<span class="muted small">jetzt {r.quantity} im Humidor</span>{/if}
          {#if r.error}<span class="error small">{r.error}</span>{/if}
        </li>
      {/each}
    </ul>
    <div class="row"><a class="btn" href="/">Zur Sammlung</a></div>
  </div>
{:else}
  <div class="card grid">
    <div class="sampler-head">
      {#if sampler.image_url}<img src={sampler.image_url} alt="" />{/if}
      <div>
        <h2>{sampler.name}</h2>
        <div class="muted small">
          {sampler.items.length} Positionen{sampler.price ? ` · ${euro(sampler.price)}` : ''}{sampler.format ? ` · Format ${sampler.format}` : ''}
        </div>
        {#if replaced}
          <p class="note small">
            Laut Beschreibung wurden {replaced} Zigarre{replaced > 1 ? 'n' : ''} ausgetauscht. Vorausgewählt ist jeweils der
            <strong>Ersatz</strong> – also das, was aktuell im Sampler liegt. Hast Du noch einen älteren Sampler, wähle „Original“.
          </p>
        {/if}
      </div>
    </div>

    <div class="rows">
      {#each rows as r, i}
        <div class="item" class:off={!r.include}>
          <input type="checkbox" bind:checked={r.include} title="Übernehmen" />
          <div class="body">
            {#if r.replacement}
              <div class="choice">
                <label class:active={r.use === 'replacement'}>
                  <input type="radio" name="use{i}" value="replacement" bind:group={r.use} />
                  <span><strong>{r.replacement_name}</strong> <span class="chip">Ersatz</span> {euro(r.replacement_price)}</span>
                </label>
                <label class:active={r.use === 'original'}>
                  <input type="radio" name="use{i}" value="original" bind:group={r.use} />
                  <span class="muted">{r.listed_name} <span class="chip">Original</span> {euro(r.listed_price)}</span>
                </label>
              </div>
            {:else}
              <div><strong>{r.listed_name}</strong> {#if r.listed_price}<span class="muted">{euro(r.listed_price)}</span>{/if}</div>
            {/if}

            <div class="match small">
              {#if side(r)?.linked}
                <span class="ok">✓ direkt verlinkt</span>
              {:else if side(r)?.candidates?.length}
                <select bind:value={r.urls[r.use]}>
                  <option value="">– nicht übernehmen –</option>
                  {#each side(r).candidates as c}<option value={c.url}>{c.name}</option>{/each}
                  {#if r.urls[r.use] && !side(r).candidates.some((c) => c.url === r.urls[r.use])}
                    <option value={r.urls[r.use]}>{r.urls[r.use]}</option>
                  {/if}
                </select>
                <span class="muted">Vorschlag aus dem Katalog – bitte prüfen</span>
              {:else}
                <span class="warn">Nicht im Katalog gefunden.</span>
              {/if}
              {#if !side(r)?.linked}
                <input class="url" placeholder="oder cigarworld-Link einfügen" bind:value={r.urls[r.use]} />
              {/if}
              {#if side(r)?.known_cigar_id && chosenUrl(r) === side(r).url}
                <span class="chip">schon in der Sammlung – Humidor +{r.quantity}</span>
              {/if}
            </div>
          </div>
          <label class="qty small">Stück <input type="number" min="1" bind:value={r.quantity} /></label>
        </div>
      {/each}
    </div>

    {#if error}<p class="error">{error}</p>{/if}
    {#if missing.length}
      <p class="muted small">{missing.length} ausgewählte Position{missing.length > 1 ? 'en haben' : ' hat'} keine Zuordnung und {missing.length > 1 ? 'werden' : 'wird'} übersprungen.</p>
    {/if}
    <div class="row">
      <button disabled={busy || !ready.length} onclick={submit}>
        {busy ? 'Übernehme … (neue Zigarren brauchen je ca. 10 Sekunden)' : `${ready.length} Zigarren in Sammlung & Humidor übernehmen`}
      </button>
      <button class="ghost" onclick={oncancel} disabled={busy}>Abbrechen</button>
    </div>
  </div>
{/if}

<style>
  .sampler-head { display: grid; grid-template-columns: auto 1fr; gap: 16px; align-items: start; }
  .sampler-head img { width: 110px; height: 110px; object-fit: contain; background: var(--img-bg); border-radius: 10px; border: 1px solid var(--line); }
  .note { background: var(--note-bg); border: 1px solid var(--note-line); border-radius: 8px; padding: 8px 10px; margin: 8px 0 0; color: var(--ink); }
  .rows { display: grid; gap: 0; }
  .item { display: grid; grid-template-columns: auto 1fr auto; gap: 12px; align-items: start; padding: 12px 0; border-top: 1px solid var(--line); }
  .item.off { opacity: 0.5; }
  .body { display: grid; gap: 6px; }
  .choice { display: grid; gap: 4px; }
  .choice label { display: flex; flex-direction: row; gap: 8px; align-items: center; color: var(--ink); }
  .match { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  .match select { max-width: 100%; }
  .url { flex: 1; min-width: 220px; }
  .ok { color: var(--ok); }
  .warn { color: var(--warn); }
  .qty { display: flex; flex-direction: row; align-items: center; gap: 6px; }
  .qty input { width: 60px; }
  .results { margin: 0; padding-left: 18px; display: grid; gap: 6px; }
</style>
