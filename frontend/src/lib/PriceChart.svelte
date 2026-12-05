<script>
  // Preisverlauf als Stufenlinie: Ein Preis gilt, bis ein neuer Abruf einen anderen zeigt.
  // points: [{ date: 'YYYY-MM-DD', price: 8.8, source: 'excel' | 'cigarworld' }]
  import { euro } from './api.js';

  let { points = [] } = $props();

  const W = 900, H = 260, L = 64, R = 16, T = 16, B = 32;
  const day = (d) => Date.parse(d) / 864e5;
  const today = new Date().toISOString().slice(0, 10);
  const MONTHS = ['Jan', 'Feb', 'Mär', 'Apr', 'Mai', 'Jun', 'Jul', 'Aug', 'Sep', 'Okt', 'Nov', 'Dez'];

  const pts = $derived([...points].sort((a, b) => a.date.localeCompare(b.date)));
  const x0 = $derived(pts.length ? day(pts[0].date) : 0);
  const x1 = $derived(Math.max(day(today), x0 + 30));
  const prices = $derived(pts.map((p) => p.price));
  const lo = $derived(Math.max(0, Math.floor(Math.min(...prices) * 0.9 * 2) / 2));
  const hi = $derived(Math.ceil(Math.max(...prices) * 1.1 * 2) / 2 || 1);

  const X = (d) => L + ((day(d) - x0) / (x1 - x0)) * (W - L - R);
  const Y = (v) => T + (1 - (v - lo) / (hi - lo || 1)) * (H - T - B);

  const path = $derived.by(() => {
    if (!pts.length) return '';
    let d = `M${X(pts[0].date)} ${Y(pts[0].price)}`;
    for (let i = 1; i < pts.length; i++) d += `H${X(pts[i].date)}V${Y(pts[i].price)}`;
    return d + `H${X(today)}`;
  });

  const yTicks = $derived.by(() => {
    const step = (hi - lo) / 4;
    return [0, 1, 2, 3, 4].map((i) => lo + i * step);
  });

  // Monatsmarken: höchstens ~6 Beschriftungen
  const xTicks = $derived.by(() => {
    if (!pts.length) return [];
    const start = new Date(x0 * 864e5), end = new Date(x1 * 864e5);
    const months = (end.getUTCFullYear() - start.getUTCFullYear()) * 12 + end.getUTCMonth() - start.getUTCMonth();
    const every = [1, 2, 3, 6, 12].find((n) => months / n <= 6) ?? 12;
    const ticks = [];
    const d = new Date(Date.UTC(start.getUTCFullYear(), start.getUTCMonth(), 1));
    while (d <= end) {
      if (d.getUTCMonth() % every === 0 && d.getTime() / 864e5 >= x0) {
        const iso = d.toISOString().slice(0, 10);
        ticks.push({ iso, label: `${MONTHS[d.getUTCMonth()]} ${String(d.getUTCFullYear()).slice(2)}` });
      }
      d.setUTCMonth(d.getUTCMonth() + 1);
    }
    return ticks;
  });

  const first = $derived(pts[0]);
  const last = $derived(pts.at(-1));
  const change = $derived(first && last && first !== last ? ((last.price - first.price) / first.price) * 100 : null);
  const fmt = (d) => new Date(d).toLocaleDateString('de-DE');
</script>

{#if pts.length === 0}
  <p class="muted">Noch keine Preise gespeichert.</p>
{:else}
  <p class="summary">
    <strong>{euro(last.price)}</strong>
    {#if change !== null && Math.abs(change) >= 0.05}
      <span class:up={change > 0} class:down={change < 0}>
        {change > 0 ? '+' : ''}{change.toFixed(1).replace('.', ',')} % seit {fmt(first.date)}
      </span>
    {:else}
      <span class="muted">seit {fmt(first.date)} unverändert</span>
    {/if}
  </p>
  <svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Preisverlauf">
    {#each yTicks as v}
      <line x1={L} x2={W - R} y1={Y(v)} y2={Y(v)} stroke="var(--line)" />
      <text x={L - 8} y={Y(v) + 4} text-anchor="end" font-size="13" fill="var(--ink-soft)">{euro(v)}</text>
    {/each}
    {#each xTicks as t}
      <line x1={X(t.iso)} x2={X(t.iso)} y1={H - B} y2={H - B + 4} stroke="var(--ink-soft)" />
      <text x={X(t.iso)} y={H - B + 18} text-anchor="middle" font-size="13" fill="var(--ink-soft)">{t.label}</text>
    {/each}
    <line x1={L} x2={W - R} y1={H - B} y2={H - B} stroke="var(--ink-soft)" />
    <path d={path} fill="none" stroke="var(--accent)" stroke-width="2.25" />
    {#each pts as p}
      <circle cx={X(p.date)} cy={Y(p.price)} r={p.source === 'excel' ? 4.5 : 3}
        fill={p.source === 'excel' ? 'var(--card)' : 'var(--accent)'} stroke="var(--accent)" stroke-width="2">
        <title>{fmt(p.date)}: {euro(p.price)}{p.source === 'excel' ? ' (aus Deiner Excel)' : ''}</title>
      </circle>
    {/each}
  </svg>
  <p class="muted small">
    {pts.length} Preispunkte · offener Kreis = Wert aus Deiner Excel · neue Preise kommen jeden Montag automatisch dazu
  </p>
{/if}

<style>
  .summary { display: flex; gap: 10px; align-items: baseline; margin: 0 0 6px; }
  .summary strong { font-size: 1.3rem; }
  .up { color: var(--bad); }
  .down { color: var(--ok); }
</style>
