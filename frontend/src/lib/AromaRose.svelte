<script>
  // Aromarose wie bei cigarworld: 12 Segmente, Radius = Wert (0-8).
  // profiles: [{ values: {holz: 4, ...}, color?: '#hex', label?: '...' }]
  // Das erste Profil wird farbig gefüllt (bei mode="fill"), alle anderen als Umriss gezeichnet.
  import { AROMAS } from './api.js';

  let { profiles = [], size = 280, labels = true, mode = 'fill' } = $props();

  const MAX = 8;
  const pad = $derived(labels ? 48 : 4);
  const r = $derived(size / 2 - pad);
  const c = $derived(size / 2);

  const ang = (i) => ((i * 30 - 15 - 90) * Math.PI) / 180;
  const pt = (a, rad) => [c + rad * Math.cos(a), c + rad * Math.sin(a)];

  function wedge(i, v) {
    const rad = (r * v) / MAX;
    if (rad <= 0) return '';
    const [x0, y0] = pt(ang(i), rad);
    const [x1, y1] = pt(ang(i + 1), rad);
    return `M${c} ${c}L${x0} ${y0}A${rad} ${rad} 0 0 1 ${x1} ${y1}Z`;
  }

  function outline(values) {
    let d = '';
    AROMAS.forEach((a, i) => {
      const rad = (r * (values[a.key] ?? 0)) / MAX;
      const [x0, y0] = pt(ang(i), rad);
      const [x1, y1] = pt(ang(i + 1), rad);
      d += `${i === 0 ? 'M' : 'L'}${x0} ${y0}A${rad} ${rad} 0 0 1 ${x1} ${y1}`;
    });
    return d + 'Z';
  }
</script>

<svg viewBox="0 0 {size} {size}" width="100%" style="max-width:{size}px" role="img" aria-label="Aromaprofil">
  {#each [2, 4, 6, 8] as ring}
    <circle cx={c} cy={c} r={(r * ring) / MAX} fill="none" stroke="var(--line)" stroke-width="1" />
  {/each}
  {#each AROMAS as _, i}
    {@const [x, y] = pt(ang(i), r)}
    <line x1={c} y1={c} x2={x} y2={y} stroke="var(--line)" stroke-width="0.75" />
  {/each}

  {#each profiles as p, idx}
    {#if p?.values}
      {#if idx === 0 && mode === 'fill'}
        {#each AROMAS as a, i}
          <path d={wedge(i, p.values[a.key] ?? 0)} fill={a.color} fill-opacity="0.85" stroke="#fff" stroke-width="0.75">
            <title>{a.label}: {p.values[a.key] ?? '–'}</title>
          </path>
        {/each}
      {:else}
        <path d={outline(p.values)} fill={p.color ?? '#333'} fill-opacity="0.08" stroke={p.color ?? '#333'} stroke-width="2.25" />
      {/if}
    {/if}
  {/each}

  {#if labels}
    {#each AROMAS as a, i}
      {@const mid = (ang(i) + ang(i + 1)) / 2}
      {@const [x, y] = pt(mid, r + 20)}
      <text {x} y={y + 4} text-anchor="middle" font-size="11.5" fill="var(--ink-soft)">{a.label}</text>
    {/each}
  {/if}
</svg>
