<script>
  import { PROPS } from './api.js';
  // rows: [{ label, color, values }]
  let { rows = [] } = $props();
</script>

<div class="bars">
  {#each PROPS as p}
    <div class="row">
      <span class="label">{p.label}</span>
      <div class="tracks">
        {#each rows as row}
          {@const v = row.values?.[p.key]}
          <div class="track" title="{row.label ?? ''} {v ?? '–'}/8">
            <div class="fill" style="width:{((v ?? 0) / 8) * 100}%; background:{row.color ?? 'var(--accent)'}"></div>
          </div>
        {/each}
      </div>
      {#if rows.length === 1}<span class="val">{rows[0].values?.[p.key] ?? '–'}</span>{/if}
    </div>
  {/each}
</div>

<style>
  .bars { display: grid; gap: 8px; }
  .row { display: grid; grid-template-columns: 130px 1fr 24px; gap: 10px; align-items: center; font-size: 0.9rem; }
  .label { color: var(--ink-soft); }
  .tracks { display: grid; gap: 3px; }
  .track { height: 9px; background: var(--line); border-radius: 5px; overflow: hidden; }
  .fill { height: 100%; border-radius: 5px; }
  .val { text-align: right; font-variant-numeric: tabular-nums; }
</style>
