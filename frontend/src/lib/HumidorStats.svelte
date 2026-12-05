<script>
  // Statistik zum aktuellen Humidor-Bestand. Fehlende Angaben (kein Preis, nicht mit cigarworld
  // verknüpft, Feld unbekannt) werden ausgewiesen statt verschluckt.
  import { api, euro } from './api.js';

  let { onclose } = $props();
  let st = $state(null);
  let error = $state('');
  let showAll = $state({});
  const LIMIT = 6;

  $effect(() => {
    api.get('/stats/humidor').then((x) => (st = x)).catch((e) => (error = e.message));
  });

  // Lange Listen: die größten zeigen, Rest als „Sonstige“ (unbekannt bleibt separat sichtbar)
  function visible(d) {
    if (showAll[d.key] || d.items.length <= LIMIT + 1) return d.items;
    const known = d.items.filter((x) => x.label !== 'unbekannt');
    const unknown = d.items.filter((x) => x.label === 'unbekannt');
    const head = known.slice(0, LIMIT);
    const rest = known.slice(LIMIT);
    const other = rest.length
      ? [{ label: `Sonstige (${rest.length})`, pieces: rest.reduce((n, x) => n + x.pieces, 0), share: Math.round(rest.reduce((n, x) => n + x.share, 0) * 10) / 10, other: true }]
      : [];
    return [...head, ...other, ...unknown];
  }
  const num = (v) => (Number.isInteger(v) ? v : String(v).replace('.', ','));
  const onKey = (e) => e.key === 'Escape' && onclose();
</script>

<svelte:window onkeydown={onKey} />

<div class="backdrop" onclick={onclose} role="presentation"></div>
<aside class="drawer" aria-label="Humidor-Statistik">
  <div class="head">
    <h2>Humidor-Statistik</h2>
    <button class="ghost close" onclick={onclose} aria-label="Schließen">×</button>
  </div>

  {#if error}
    <p class="error">{error}</p>
  {:else if !st}
    <p class="muted">Lade …</p>
  {:else if !st.pieces}
    <p class="muted">Dein Humidor ist gerade leer.{st.wish ? ` ${st.wish} Zigarren stehen auf der Wunschliste.` : ''}</p>
  {:else}
    <div class="kpis">
      <div><strong>{st.pieces}</strong><span>Zigarren</span></div>
      <div><strong>{st.kinds}</strong><span>Sorten</span></div>
      <div><strong>{euro(st.value)}</strong><span>Wert heute{st.value_pieces < st.pieces ? '*' : ''}</span></div>
      <div><strong>{st.avg_price != null ? euro(st.avg_price) : '–'}</strong><span>Ø pro Stück</span></div>
      {#if st.paid != null}
        <div><strong>{euro(st.paid)}</strong><span>bezahlt{st.paid_pieces < st.pieces ? ` (${st.paid_pieces} Stück)` : ''}</span></div>
      {/if}
      {#if st.wish}<div><strong>{st.wish}</strong><span>Wunschliste</span></div>{/if}
    </div>

    {#if st.issues.no_price.length || st.issues.not_linked.length || st.issues.old_price.length}
      <div class="notes small">
        {#if st.issues.no_price.length}
          <p>
            * {st.issues.no_price.reduce((n, x) => n + x.qty, 0)} Stück ohne bekannten Preis sind im Wert nicht enthalten:
            {#each st.issues.no_price as x, i}<a href="/cigar/{x.id}">{x.name}</a>{i < st.issues.no_price.length - 1 ? ', ' : ''}{/each}
          </p>
        {/if}
        {#if st.issues.old_price.length}
          <p>{st.issues.old_price.length} Sorte{st.issues.old_price.length > 1 ? 'n' : ''} mit Preis aus Deiner Excel (noch kein aktueller Abruf).</p>
        {/if}
        {#if st.issues.not_linked.length}
          <p>
            Nicht mit cigarworld verknüpft – Herkunft und Tabak daher „unbekannt“:
            {#each st.issues.not_linked as x, i}<a href="/cigar/{x.id}">{x.name}</a>{i < st.issues.not_linked.length - 1 ? ', ' : ''}{/each}
          </p>
        {/if}
      </div>
    {/if}

    {#if st.top.length}
      <h3>Wertvollste Bestände</h3>
      <ol class="top">
        {#each st.top as t}
          <li><a href="/cigar/{t.id}">{t.name}</a><span class="muted">{t.qty} × · {euro(t.value)}</span></li>
        {/each}
      </ol>
    {/if}

    {#each st.distributions as d (d.key)}
      <h3>{d.label}</h3>
      <div class="bars">
        {#each visible(d) as it}
          <div class="bar" class:unknown={it.label === 'unbekannt'}>
            <span class="lbl" title={it.label}>{it.label}</span>
            <span class="track"><span class="fill" style="width:{it.share}%"></span></span>
            <span class="val">{num(it.share)} %</span>
          </div>
        {/each}
      </div>
      {#if d.items.length > LIMIT + 1}
        <button class="ghost tiny" onclick={() => (showAll = { ...showAll, [d.key]: !showAll[d.key] })}>
          {showAll[d.key] ? 'weniger' : 'alle anzeigen'}
        </button>
      {/if}
    {/each}
    <p class="muted small foot">
      Anteile nach Stückzahl. Mischungen wie „Honduras, Nicaragua“ werden zu gleichen Teilen auf die Länder verteilt.
    </p>
  {/if}
</aside>

<style>
  .backdrop { position: fixed; inset: 0; background: rgba(0, 0, 0, 0.35); z-index: 40; }
  .drawer {
    position: fixed; z-index: 41; left: 0; top: 0; bottom: 0; width: min(460px, 100vw);
    background: var(--card); border-right: 1px solid var(--line); overflow-y: auto;
    padding: calc(env(safe-area-inset-top) + 16px) 20px calc(env(safe-area-inset-bottom) + 24px);
    box-shadow: 8px 0 30px rgba(0, 0, 0, 0.25);
  }
  .head { display: flex; justify-content: space-between; align-items: center; }
  .close { font-size: 1.3rem; line-height: 1; padding: 4px 12px; }
  h3 { font-size: 1rem; margin: 20px 0 8px; }
  .kpis { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin-top: 8px; }
  .kpis div { background: var(--bg); border-radius: 10px; padding: 10px 12px; }
  .kpis strong { display: block; font-size: 1.25rem; font-family: Georgia, serif; }
  .kpis span { font-size: 0.8rem; color: var(--ink-soft); }
  .notes { background: var(--note-bg); border: 1px solid var(--note-line); border-radius: 8px; padding: 4px 12px; margin-top: 12px; }
  .notes p { margin: 8px 0; }
  .top { margin: 0; padding-left: 20px; display: grid; gap: 4px; }
  .top li { display: flex; justify-content: space-between; gap: 10px; }
  .top a { color: var(--ink); }
  .bars { display: grid; gap: 6px; }
  .bar { display: grid; grid-template-columns: 130px 1fr 52px; gap: 8px; align-items: center; font-size: 0.88rem; }
  .lbl { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .track { height: 10px; background: var(--line); border-radius: 5px; overflow: hidden; }
  .fill { display: block; height: 100%; background: var(--accent); border-radius: 5px; }
  .unknown .fill { background: var(--ink-soft); opacity: 0.5; }
  .unknown .lbl { color: var(--ink-soft); font-style: italic; }
  .val { text-align: right; font-variant-numeric: tabular-nums; }
  .tiny { padding: 2px 8px; font-size: 0.8rem; margin-top: 6px; }
  .foot { margin-top: 20px; }
</style>
