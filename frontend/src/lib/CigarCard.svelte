<script>
  // Karte in der Sammlung. preview: 'dynamic' (Bild, beim Drüberfahren Aroma), 'aroma' oder 'image'
  import { euro, dominantAromas } from './api.js';
  import AromaRose from './AromaRose.svelte';

  let { c, preview = 'dynamic', open = false, selected = false, onopen, onselect } = $props();
  const title = $derived(c.series && c.series !== c.brand ? `${c.brand} ${c.series}` : c.brand);
</script>

<div class="card item" class:sel={selected} class:open>
  <a class="vis {preview}" class:hasimg={!!c.image} href="/cigar/{c.id}" onclick={(e) => onopen(e, c.id)}>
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
    <a class="name" href="/cigar/{c.id}" onclick={(e) => onopen(e, c.id)}>{title}</a>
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
    <input type="checkbox" checked={selected} onchange={() => onselect(c.id)} />
  </label>
</div>

<style>
  .item { display: grid; grid-template-columns: 110px 1fr auto; gap: 12px; align-items: center; padding: 10px; }
  .item.sel { border-color: var(--accent); }
  .item.open { border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent) inset; }
  .name { font-weight: 600; color: var(--ink); text-decoration: none; font-size: 1.02rem; }
  .tags, .meta { margin-top: 6px; gap: 6px; }
  .pick { align-self: start; }
  .vis { position: relative; display: block; width: 110px; height: 110px; }
  .vis > * { position: absolute; inset: 0; transition: opacity 0.18s ease; }
  .thumb { width: 110px; height: 110px; object-fit: contain; background: var(--img-bg); border-radius: 10px; }
  .rose-layer { background: var(--card); border-radius: 10px; }
  .vis.dynamic.hasimg .rose-layer { opacity: 0; }
  .vis.dynamic.hasimg:hover .rose-layer, .vis.dynamic.hasimg:focus-visible .rose-layer { opacity: 1; }
  .vis.dynamic.hasimg:hover .thumb, .vis.dynamic.hasimg:focus-visible .thumb { opacity: 0; }
  .placeholder { width: 110px; height: 110px; display: grid; place-items: center; text-align: center; border: 1px dashed var(--line); border-radius: 50%; }
  @media (max-width: 700px) {
    .item { grid-template-columns: 84px 1fr auto; gap: 10px; }
    .vis, .thumb, .placeholder { width: 84px; height: 84px; }
    .vis :global(svg) { max-width: 84px; }
  }
</style>
