<script>
  // Vorschau des Teilen-Bilds mit „Teilen“ (wo der Browser es erlaubt) und „Bild speichern“.
  import { untrack } from 'svelte';
  import { makeShareImage } from './shareCard.js';

  let { d, mine = null, onclose } = $props();
  let img = $state(null);
  let error = $state('');
  let includeMine = $state(untrack(() => !!mine));

  $effect(() => {
    const withMine = includeMine;
    img = null;
    makeShareImage(d, withMine ? mine : null)
      .then((x) => (img = x))
      .catch((e) => (error = 'Bild konnte nicht erzeugt werden: ' + e.message));
  });

  const file = $derived(img ? new File([img.blob], img.filename, { type: 'image/png' }) : null);
  const canShare = $derived(!!file && typeof navigator !== 'undefined' && navigator.canShare?.({ files: [file] }));

  async function share() {
    try {
      await navigator.share({ files: [file], title: d.name, text: `${d.name} – aus meiner Cigarumo-Sammlung` });
    } catch (e) {
      if (e.name !== 'AbortError') error = e.message;
    }
  }
</script>

<svelte:window onkeydown={(e) => e.key === 'Escape' && onclose()} />

<div class="backdrop" onclick={onclose} role="presentation"></div>
<div class="dialog card" role="dialog" aria-label="Teilen">
  <div class="head">
    <h2>Teilen</h2>
    <button class="ghost close" onclick={onclose} aria-label="Schließen">×</button>
  </div>
  {#if error}<p class="error">{error}</p>{/if}
  <div class="preview">
    {#if img}<img src={img.url} alt="Teilen-Bild von {d.name}" />{:else}<p class="muted">Erzeuge Bild …</p>{/if}
  </div>
  {#if mine}
    <label class="check"><input type="checkbox" bind:checked={includeMine} /> Meine Aromawahrnehmung einzeichnen</label>
  {/if}
  <div class="row">
    {#if canShare}<button onclick={share}>Teilen …</button>{/if}
    {#if img}<a class="btn {canShare ? 'ghost' : ''}" href={img.url} download={img.filename}>Bild speichern</a>{/if}
  </div>
  {#if img && !canShare}
    <p class="muted small">
      Direktes Teilen erlaubt der Browser nur über eine verschlüsselte Verbindung (HTTPS). Auf dem iPhone:
      Bild gedrückt halten → „In Fotos sichern“ oder „Teilen“, dann z. B. per WhatsApp schicken.
    </p>
  {/if}
</div>

<style>
  .backdrop { position: fixed; inset: 0; background: rgba(0, 0, 0, 0.45); z-index: 50; }
  .dialog {
    position: fixed; z-index: 51; left: 50%; top: 50%; transform: translate(-50%, -50%);
    width: min(520px, calc(100vw - 24px)); max-height: calc(100vh - 40px); overflow-y: auto; display: grid; gap: 12px;
  }
  .head { display: flex; justify-content: space-between; align-items: center; }
  .head h2 { margin: 0; }
  .close { font-size: 1.3rem; line-height: 1; padding: 4px 12px; }
  .preview { display: grid; place-items: center; min-height: 200px; }
  .preview img { width: 100%; height: auto; border-radius: 10px; border: 1px solid var(--line); }
  .check { display: flex; flex-direction: row; align-items: center; gap: 8px; color: var(--ink); }
</style>
