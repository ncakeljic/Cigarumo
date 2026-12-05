<script>
  // Mehrere Formate derselben Serie als eine Karte. Ein Klick klappt die Formate auf,
  // ein Klick auf ein Format öffnet dessen Steckbrief.
  import { euro, dominantAromas, AROMAS } from './api.js';
  import AromaRose from './AromaRose.svelte';

  let { g, preview = 'dynamic', openId = null, selected = [], onopen, onselect } = $props();

  const hasOpen = $derived(g.members.some((m) => String(m.id) === openId));
  let expanded = $state(false);
  $effect(() => {
    if (hasOpen) expanded = true; // offener Steckbrief gehört dazu: Formate zeigen
  });

  const title = $derived(g.rep.series && g.rep.series !== g.rep.brand ? `${g.rep.brand} ${g.rep.series}` : g.rep.brand);
  const image = $derived(g.members.find((m) => m.image)?.image ?? null);
  // Aromarose: Durchschnitt der Formate mit Profil
  const aromas = $derived.by(() => {
    const withA = g.members.filter((m) => m.aromas);
    if (!withA.length) return null;
    return Object.fromEntries(AROMAS.map((a) => [a.key, withA.reduce((n, m) => n + (m.aromas[a.key] ?? 0), 0) / withA.length]));
  });
  const prices = $derived(g.members.map((m) => m.price).filter((p) => p != null));
  const priceText = $derived(
    !prices.length ? '–' : Math.min(...prices) === Math.max(...prices) ? euro(prices[0]) : `${euro(Math.min(...prices))} – ${euro(Math.max(...prices))}`
  );
  const sessions = $derived(g.members.reduce((n, m) => n + (m.sessions || 0), 0));
</script>

<div class="card item" class:open={hasOpen}>
  <button class="head" onclick={() => (expanded = !expanded)} aria-expanded={expanded}>
    <span class="vis {preview}" class:hasimg={!!image}>
      {#if preview !== 'aroma' && image}
        <img class="thumb" src={image} alt={title} loading="lazy" />
      {/if}
      {#if preview !== 'image' || !image}
        <span class="rose-layer">
          {#if aromas}
            <AromaRose profiles={[{ values: aromas }]} size={110} labels={false} />
          {:else}
            <span class="placeholder muted small">{preview === 'image' ? 'kein Bild' : 'kein Aromaprofil'}</span>
          {/if}
        </span>
      {/if}
      <span class="stack" aria-hidden="true"></span>
    </span>
    <span class="info">
      <span class="name">{title}</span>
      <span class="muted small">{[`${g.members.length} Formate`, g.rep.country].filter(Boolean).join(' · ')}</span>
      <span class="row small tags">
        {#each dominantAromas(aromas) as a}<span class="chip" style="background:{a.color}33">{a.label}</span>{/each}
      </span>
      <span class="row small meta">
        <span>{priceText}</span>
        {#if g.rep.my_rating}<span>★ bis {g.rep.my_rating}/10</span>{/if}
        {#if sessions}<span class="muted">{sessions}× geraucht</span>{/if}
        {#if g.rep.stock}<span class="chip">{g.rep.stock} im Humidor</span>{/if}
      </span>
    </span>
    <span class="caret" aria-hidden="true">{expanded ? '▴' : '▾'}</span>
  </button>

  {#if expanded}
    <ul class="formats">
      {#each g.members as m (m.id)}
        <li class:active={String(m.id) === openId}>
          <a href="/cigar/{m.id}" onclick={(e) => onopen(e, m.id)}>
            <strong>{m.format ?? m.name}</strong>
            <span class="muted small">
              {[m.ring_gauge && m.length_cm ? `${m.ring_gauge} × ${m.length_cm} cm` : null, euro(m.price),
                m.my_rating ? `★ ${m.my_rating}/10` : null, m.stock ? `${m.stock} im Humidor` : null].filter(Boolean).join(' · ')}
            </span>
          </a>
          <label title="Zum Vergleich auswählen">
            <input type="checkbox" checked={selected.includes(m.id)} onchange={() => onselect(m.id)} />
          </label>
        </li>
      {/each}
    </ul>
  {/if}
</div>

<style>
  .item { padding: 10px; }
  .item.open { border-color: var(--accent); }
  .head {
    all: unset; box-sizing: border-box; cursor: pointer; width: 100%;
    display: grid; grid-template-columns: 110px 1fr auto; gap: 12px; align-items: center;
  }
  .head:focus-visible { outline: 2px solid var(--accent); border-radius: 10px; }
  .info { display: grid; gap: 2px; min-width: 0; }
  .name { font-weight: 600; color: var(--ink); font-size: 1.02rem; }
  .tags, .meta { margin-top: 4px; gap: 6px; }
  .caret { align-self: start; color: var(--ink-soft); font-size: 1.1rem; padding: 0 4px; }
  .vis { position: relative; display: block; width: 110px; height: 110px; }
  .vis > :not(.stack) { position: absolute; inset: 0; transition: opacity 0.18s ease; }
  .thumb { width: 110px; height: 110px; object-fit: contain; background: var(--img-bg); border-radius: 10px; }
  .rose-layer { background: var(--card); border-radius: 10px; display: block; }
  .vis.dynamic.hasimg .rose-layer { opacity: 0; }
  .head:hover .vis.dynamic.hasimg .rose-layer { opacity: 1; }
  .head:hover .vis.dynamic.hasimg .thumb { opacity: 0; }
  .placeholder { width: 110px; height: 110px; display: grid; place-items: center; text-align: center; border: 1px dashed var(--line); border-radius: 50%; }
  /* angedeuteter Stapel hinter dem Bild: mehrere Formate */
  .stack { position: absolute; inset: 4px -4px -4px 4px; border: 1px solid var(--line); border-radius: 10px; z-index: -1; background: var(--bg); }
  .vis { z-index: 0; }
  .formats { list-style: none; margin: 10px 0 0; padding: 0; border-top: 1px solid var(--line); }
  .formats li { display: flex; align-items: center; gap: 8px; border-bottom: 1px solid var(--line); }
  .formats li:last-child { border-bottom: none; }
  .formats li.active { background: var(--bg); }
  .formats a { flex: 1; display: grid; gap: 2px; padding: 8px 6px; color: var(--ink); text-decoration: none; border-radius: 8px; }
  .formats a:hover { background: var(--bg); }
  .formats label { padding: 0 6px; }
  @media (max-width: 700px) {
    .head { grid-template-columns: 84px 1fr auto; gap: 10px; }
    .vis, .thumb, .placeholder { width: 84px; height: 84px; }
    .vis :global(svg) { max-width: 84px; }
  }
</style>
