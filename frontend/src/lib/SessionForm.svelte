<script>
  import { untrack } from 'svelte';
  import { AROMAS, SCALE_MIN } from './api.js';
  import { settings } from './settings.js';

  // session: bestehende Session zum Bearbeiten oder null; community: cigarworld-Aromen zum Vorbelegen
  let { session = null, community = null, stock = 0, onsave, oncancel } = $props();
  // Das Formular startet mit den Werten beim Öffnen (bewusst keine Live-Bindung an die Props)
  const init = untrack(() => ({ session, community, stock }));
  let takeOne = $state(!init.session && init.stock > 0 && $settings.take_from_humidor);

  const today = new Date().toISOString().slice(0, 10);
  let f = $state(untrack(() => ({
    date: session ? (session.date ?? '') : '',
    duration_min: session?.duration_min ?? '',
    overall: session?.overall ?? 7,
    strength: session?.strength ?? '',
    burn: session?.burn ?? '',
    draw: session?.draw ?? '',
    drink: session?.drink ?? '',
    occasion: session?.occasion ?? '',
    notes: session?.notes ?? ''
  })));
  let ownAromas = $state(!!init.session?.aromas);
  let aromas = $state({ ...(init.session?.aromas ?? init.community ?? Object.fromEntries(AROMAS.map((a) => [a.key, SCALE_MIN]))) });
  let saving = $state(false);

  const num = (v) => (v === '' || v == null ? null : Number(v));

  async function submit(e) {
    e.preventDefault();
    saving = true;
    await onsave({
      ...f,
      date: f.date || null,
      duration_min: num(f.duration_min),
      overall: num(f.overall),
      strength: num(f.strength),
      burn: num(f.burn),
      draw: num(f.draw),
      drink: f.drink || null,
      occasion: f.occasion || null,
      notes: f.notes || null,
      aromas: ownAromas ? aromas : null,
      take_from_humidor: !session && takeOne
    });
    saving = false;
  }
</script>

<form class="grid form" onsubmit={submit}>
  <div class="row">
    <label>Datum (optional)
      <span class="row nowrap">
        <input type="date" bind:value={f.date} />
        {#if !f.date}<button type="button" class="ghost tiny" onclick={() => (f.date = today)}>Heute</button>
        {:else}<button type="button" class="ghost tiny" onclick={() => (f.date = '')}>×</button>{/if}
      </span>
    </label>
    <label>Rauchdauer (min) <input type="number" min="0" bind:value={f.duration_min} style="width:110px" /></label>
    <label>Gesamtnote: <strong>{f.overall}/10</strong> <input type="range" min="1" max="10" bind:value={f.overall} /></label>
  </div>
  <div class="row">
    <label>Stärke (1–8) <input type="number" min="1" max="8" bind:value={f.strength} style="width:80px" /></label>
    <label>Abbrand (1–8) <input type="number" min="1" max="8" bind:value={f.burn} style="width:80px" /></label>
    <label>Zug (1–8) <input type="number" min="1" max="8" bind:value={f.draw} style="width:80px" /></label>
  </div>
  <div class="row">
    <label class="grow">Getränk <input bind:value={f.drink} placeholder="z. B. Espresso, Rum" /></label>
    <label class="grow">Anlass <input bind:value={f.occasion} placeholder="z. B. Sonntag, nach dem Essen" /></label>
  </div>
  <label>Notizen <textarea bind:value={f.notes} placeholder="Erstes Drittel … zweites Drittel … letztes Drittel …"></textarea></label>

  {#if !session && stock > 0}
    <label class="check"><input type="checkbox" bind:checked={takeOne} /> 1 Stück aus dem Humidor nehmen (noch {stock})</label>
  {/if}
  <label class="check"><input type="checkbox" bind:checked={ownAromas} /> Eigenes Aromaprofil eintragen</label>
  {#if ownAromas}
    <div class="aromas">
      {#each AROMAS as a}
        <label class="slider">
          <span><i style="background:{a.color}"></i>{a.label} <strong>{aromas[a.key]}</strong></span>
          <input type="range" min={SCALE_MIN} max="8" bind:value={aromas[a.key]} />
        </label>
      {/each}
    </div>
    {#if community && !session}<p class="muted small">Vorbelegt mit den cigarworld-Werten – schieb hin, was Du anders schmeckst.</p>{/if}
  {/if}

  <div class="row">
    <button type="submit" disabled={saving}>{saving ? 'Speichere …' : 'Speichern'}</button>
    <button type="button" class="ghost" onclick={oncancel}>Abbrechen</button>
  </div>
</form>

<style>
  .form { border-top: 1px solid var(--line); padding: 12px 0; }
  .grow { flex: 1; min-width: 180px; }
  .nowrap { flex-wrap: nowrap; gap: 6px; }
  .tiny { padding: 6px 10px; }
  .check { display: flex; flex-direction: row; align-items: center; gap: 6px; }
  .aromas { display: grid; gap: 8px 20px; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); }
  .slider span { display: flex; align-items: center; gap: 6px; }
  .slider strong { margin-left: auto; color: var(--ink); }
  i { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }
  input[type='range'] { padding: 0; }
</style>
