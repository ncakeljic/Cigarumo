<script>
  // Steckbrief einer Zigarre – als eigene Seite oder als Seitenleiste neben der Sammlung.
  // onclose: zeigt einen Schließen-Knopf (Seitenleiste); onchange: Sammlung neu laden nach Änderungen
  import { goto } from '$app/navigation';
  import { api, euro, AROMAS, CW } from './api.js';
  import AromaRose from './AromaRose.svelte';
  import PropBars from './PropBars.svelte';
  import SessionForm from './SessionForm.svelte';
  import PriceChart from './PriceChart.svelte';
  import ShareDialog from './ShareDialog.svelte';

  let { id, onclose = null, onchange = () => {} } = $props();

  const fmtDate = (x) => (x ? new Date(x).toLocaleDateString('de-DE') : '');
  let d = $state(null);
  let error = $state('');
  let busy = $state(false);
  let showForm = $state(false);
  let editing = $state(null);
  let hum = $state({ quantity: 0, wish: false, purchase_price: null, note: null });
  let showAllReviews = $state(false);
  let linkUrl = $state('');
  let similar = $state([]);
  let sharing = $state(false);
  let others = $state([]);

  async function load() {
    try {
      d = await api.get(`/cigars/${id}`);
      api.get(`/cigars/${id}/similar`).then((x) => (similar = x)).catch(() => (similar = []));
      hum = d.humidor ?? { quantity: 0, wish: false, purchase_price: null, note: null };
    } catch (e) {
      error = e.message;
    }
  }
  $effect(() => {
    id;
    d = null;
    error = '';
    showForm = false;
    editing = null;
    load();
  });

  async function reload() {
    await load();
    onchange();
  }

  const myAromas = $derived.by(() => {
    const withA = (d?.smoke_sessions ?? []).filter((s) => s.aromas);
    if (!withA.length) return null;
    return Object.fromEntries(
      AROMAS.map((a) => [a.key, withA.reduce((sum, s) => sum + (s.aromas[a.key] ?? 0), 0) / withA.length])
    );
  });

  const facts = $derived.by(() => {
    if (!d) return [];
    const c = d.cigar;
    const join = (...xs) => xs.filter(Boolean).join(', ');
    return [
      ['Marke', d.brand], ['Serie', d.series], ['Format', c.format_name],
      ['Herkunft', c.country], ['Länge', c.length_cm ? `${c.length_cm} cm (${c.length_in}″)` : null],
      ['Ringmaß', c.ring_gauge ? `${c.ring_gauge} (${c.diameter_cm} cm)` : null],
      ['Herstellung', c.manufacture], ['Deckblatt', join(c.wrapper_country, c.wrapper_variety, c.wrapper_property)],
      ['Umblatt', join(c.binder_country, c.binder_variety, c.binder_property)],
      ['Einlage', join(c.filler_country, c.filler_variety, c.filler_property)],
      ['Tabacalera', c.tabacalera], ['Boxpressed', c.boxpressed == null ? null : c.boxpressed ? 'Ja' : 'Nein'],
      ['Im Sortiment seit', fmtDate(c.since)]
    ].filter(([, v]) => v);
  });

  async function refresh() {
    busy = true;
    try {
      await api.post(`/cigars/${d.id}/refresh`, {}, CW('Aktualisiere von cigarworld …'));
      await reload();
    } catch (e) {
      error = e.message;
    }
    busy = false;
  }

  async function link() {
    busy = true;
    error = '';
    try {
      await api.post(`/cigars/${d.id}/link`, { url: linkUrl }, CW('Verknüpfe mit cigarworld …'));
      linkUrl = '';
      await reload();
    } catch (e) {
      error = e.message;
    }
    busy = false;
  }

  async function remove() {
    if (!confirm(`„${d.name}“ mit allen Sessions löschen?`)) return;
    await api.del(`/cigars/${d.id}`);
    onchange();
    if (onclose) onclose();
    else goto('/');
  }

  async function saveHumidor() {
    hum = await api.put(`/cigars/${d.id}/humidor`, {
      ...hum,
      quantity: Number(hum.quantity) || 0,
      purchase_price: hum.purchase_price === '' || hum.purchase_price == null ? null : Number(hum.purchase_price)
    });
    onchange();
  }

  async function saveSession(body) {
    if (editing) await api.put(`/sessions/${editing.id}`, body);
    else await api.post(`/cigars/${d.id}/sessions`, body);
    showForm = false;
    editing = null;
    await reload();
  }

  async function deleteSession(s) {
    if (!confirm('Session löschen?')) return;
    await api.del(`/sessions/${s.id}`);
    await reload();
  }

</script>

{#if onclose}
  <div class="closebar">
    {#if d}<a class="small" href="/cigar/{d.id}">Als eigene Seite öffnen</a>{/if}
    <button class="ghost close" onclick={onclose} aria-label="Schließen">×</button>
  </div>
{/if}
{#if error}<p class="error">{error}</p>{/if}
{#if sharing && d}<ShareDialog {d} mine={myAromas} onclose={() => (sharing = false)} />{/if}

{#if d}
  <section class="top">
    {#if d.image}<img src={d.image} alt={d.name} />{/if}
    <div>
      <h1>{d.name}</h1>
      <div class="row small">
        <span class="chip">{euro(d.snapshot?.price_single)}</span>
        {#if d.snapshot?.price_box}<span class="chip">{d.snapshot.box_size}er Kiste {euro(d.snapshot.price_box)}</span>{/if}
        {#if d.snapshot?.available === false}<span class="chip">ausverkauft</span>{/if}
        {#if d.delisted}<span class="chip">nicht mehr gelistet</span>{/if}
        {#if d.snapshot?.smoke_minutes_estimate}<span class="chip">≈ {d.snapshot.smoke_minutes_estimate} min laut Rezensionen</span>{/if}
        {#if d.my_rating}<span class="chip">★ {d.my_rating}/10 bei Dir</span>{/if}
      </div>
      <div class="row actions">
        {#if d.linked}
          <a class="btn ghost" href={d.cigar.cw_url} target="_blank" rel="noreferrer">Bei cigarworld</a>
          <button class="ghost" disabled={busy} onclick={refresh}>{busy ? 'Aktualisiere …' : 'Daten aktualisieren'}</button>
        {/if}
        <button class="ghost" onclick={() => (sharing = true)}>Teilen</button>
        <select class="cmp" onchange={(e) => { if (e.currentTarget.value) goto(`/compare?ids=${d.id},${e.currentTarget.value}`); }}
          onfocus={() => { if (!others.length) api.get('/cigars').then((x) => (others = x.filter((c) => c.id !== d.id))); }}>
          <option value="">Vergleichen mit …</option>
          {#each others as o}<option value={o.id}>{o.name}</option>{/each}
        </select>
        <button class="ghost" onclick={remove}>Löschen</button>
      </div>
      {#if d.wish_only}
        <p class="wishnote small">☆ Nur auf Deiner <a href="/wunschliste">Wunschliste</a> – noch nicht in der Sammlung. Sobald Du Stück in den Humidor legst oder eine Session einträgst, gehört sie dazu.</p>
      {/if}
      {#if !d.linked}
        <div class="row link">
          <input bind:value={linkUrl} placeholder="cigarworld-Link einfügen, um Daten zu holen" />
          <button disabled={busy || !linkUrl} onclick={link}>{busy ? 'Lade …' : 'Verknüpfen'}</button>
        </div>
        <p class="muted small">Nicht mit cigarworld verknüpft – angezeigt werden die Werte aus Deiner Excel.</p>
      {:else if d.pending}
        <p class="muted small">Fakten und aktueller Preis werden gerade von cigarworld geholt …</p>
      {:else}
        <p class="muted small">Stand cigarworld: {fmtDate(d.snapshot?.fetched_at)}</p>
      {/if}
    </div>
  </section>

  <div class="cols">
    <div class="card">
      <h2>Aromaprofil</h2>
      {#if d.snapshot?.aromas}
        <AromaRose size={340} profiles={[{ values: d.snapshot.aromas }, ...(myAromas ? [{ values: myAromas, color: '#2f6f8f' }] : [])]} />
        <p class="muted small">
          {#if d.snapshot.source === 'excel'}Farbig: Werte aus Deiner Excel.{:else}Farbig: Durchschnitt aus {d.snapshot.aroma_count} cigarworld-Bewertungen.{/if}
          {#if myAromas}<span style="color:#2f6f8f">Blaue Linie: Deine Wahrnehmung.</span>{/if}
        </p>
      {:else}
        <p class="muted">Für diese Zigarre gibt es bei cigarworld kein Aromaprofil.</p>
      {/if}
    </div>
    <div class="card">
      <h2>Eigenschaften</h2>
      {#if d.snapshot?.props}
        <PropBars rows={[{ values: d.snapshot.props }]} />
      {:else}
        <p class="muted">Keine Werte vorhanden.</p>
      {/if}
      <h2 class="mt">Humidor</h2>
      <div class="row">
        <label>Stück <input type="number" min="0" bind:value={hum.quantity} onchange={saveHumidor} style="width:80px" /></label>
        <label>Kaufpreis € <input type="number" step="0.01" bind:value={hum.purchase_price} onchange={saveHumidor} style="width:100px" /></label>
        <label class="check"><input type="checkbox" bind:checked={hum.wish} onchange={saveHumidor} /> Wunschliste</label>
      </div>
      <label class="mt-s">Notiz <input bind:value={hum.note} onchange={saveHumidor} placeholder="z. B. Lagerort, Anlass" /></label>
    </div>
  </div>

  {#if similar.length}
    <section class="card">
      <h2>Ähnliche Zigarren in Deiner Sammlung</h2>
      <div class="similar">
        {#each similar as x (x.id)}
          <a class="sim" href={onclose ? `/?c=${x.id}` : `/cigar/${x.id}`} data-sveltekit-noscroll>
            <AromaRose profiles={[{ values: x.aromas }]} size={84} labels={false} />
            <span class="simname">{x.name}</span>
            <span class="muted small">{x.similarity} % ähnlich · {x.shared.map((k) => AROMAS.find((a) => a.key === k).label).join(', ')}</span>
          </a>
        {/each}
      </div>
    </section>
  {/if}

  <section class="card">
    <h2>Preisverlauf</h2>
    <PriceChart points={d.price_history} />
  </section>

  <section class="card">
    <div class="row between">
      <h2>Meine Sessions</h2>
      {#if !showForm}<button onclick={() => { editing = null; showForm = true; }}>+ Geraucht</button>{/if}
    </div>
    {#if showForm}
      {#key editing?.id}<SessionForm session={editing} community={d.snapshot?.aromas} stock={hum.quantity} onsave={saveSession} oncancel={() => { showForm = false; editing = null; }} />{/key}
    {/if}
    {#each d.smoke_sessions as s (s.id)}
      <div class="session">
        <div class="row between">
          <strong>{s.date ? fmtDate(s.date) : 'ohne Datum'}{s.overall ? ` · ★ ${s.overall}/10` : ''}{s.duration_min ? ` · ${s.duration_min} min` : ''}</strong>
          <span class="row">
            <button class="ghost small" onclick={() => { editing = s; showForm = true; }}>Bearbeiten</button>
            <button class="ghost small" onclick={() => deleteSession(s)}>×</button>
          </span>
        </div>
        <div class="muted small">{[s.drink, s.occasion].filter(Boolean).join(' · ')}</div>
        {#if s.notes}<p class="notes">{s.notes}</p>{/if}
      </div>
    {:else}
      {#if !showForm}<p class="muted">Noch nicht geraucht – oder noch nicht eingetragen.</p>{/if}
    {/each}
  </section>

  <div class="cols">
    <section class="card">
      <h2>Fakten</h2>
      <table><tbody>{#each facts as [k, v]}<tr><th>{k}</th><td>{v}</td></tr>{/each}</tbody></table>
    </section>
    <section class="card">
      <h2>Rezensionen bei cigarworld <span class="muted small">({d.snapshot?.rating_count ?? 0})</span></h2>
      {#each showAllReviews ? d.reviews : d.reviews.slice(0, 3) as r (r.id)}
        <div class="review">
          <div class="row between small">
            <strong>{r.author}</strong>
            <span class="muted">{fmtDate(r.date)} · Qualität {r.quality ?? '–'}/8 · Stärke {r.strength ?? '–'}/8</span>
          </div>
          <p class="small">{r.text}</p>
        </div>
      {:else}
        <p class="muted">Keine Rezensionen gespeichert.</p>
      {/each}
      {#if d.reviews.length > 3}
        <button class="ghost" onclick={() => (showAllReviews = !showAllReviews)}>{showAllReviews ? 'Weniger' : `Alle ${d.reviews.length} anzeigen`}</button>
      {/if}
    </section>
  </div>
{:else if !error}
  <p class="muted">Lade …</p>
{/if}

<style>
  .cmp { max-width: 200px; }
  .similar { display: grid; gap: 10px; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); }
  .sim { display: grid; justify-items: center; text-align: center; gap: 4px; text-decoration: none; color: var(--ink); padding: 8px; border-radius: 10px; }
  .sim:hover { background: var(--bg); }
  .simname { font-weight: 600; font-size: 0.9rem; }
  .wishnote { background: var(--note-bg); border: 1px solid var(--note-line); border-radius: 8px; padding: 6px 10px; }
  .closebar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
  .close { font-size: 1.3rem; line-height: 1; padding: 4px 12px; }
  .top { display: grid; grid-template-columns: auto 1fr; gap: 16px; align-items: center; margin-bottom: 16px; }
  .top img { width: 160px; height: 160px; object-fit: contain; background: var(--img-bg); border-radius: var(--radius); border: 1px solid var(--line); }
  .actions { margin: 10px 0 4px; }
  .cols { display: grid; gap: 16px; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); margin-bottom: 16px; }
  section.card { margin-bottom: 16px; }
  .between { justify-content: space-between; }
  .mt { margin-top: 20px; }
  .mt-s { margin-top: 10px; }
  .link { margin: 8px 0 4px; }
  .link input { flex: 1; min-width: 220px; }
  .check { display: flex; flex-direction: row; align-items: center; gap: 6px; }
  .session, .review { border-top: 1px solid var(--line); padding: 10px 0; }
  .notes { white-space: pre-wrap; margin: 6px 0 0; }
  button.small { padding: 4px 8px; font-size: 0.85rem; }
  @media (max-width: 560px) {
    .top { grid-template-columns: 1fr; }
    .top img { width: 120px; height: 120px; }
  }
</style>
