<script>
  import '../app.css';
  import { onMount } from 'svelte';
  import { page } from '$app/state';
  import { loading } from '$lib/api.js';
  import { loadSettings } from '$lib/settings.js';
  import HumidorStats from '$lib/HumidorStats.svelte';

  let statsOpen = $state(false);

  let { children } = $props();

  onMount(loadSettings);

  const links = [
    { href: '/', label: 'Sammlung', icon: 'M4 5h16M4 12h16M4 19h16' },
    { href: '/add', label: 'Hinzufügen', icon: 'M12 5v14M5 12h14' },
    { href: '/wunschliste', label: 'Wunschliste', short: 'Merkliste', icon: 'M12 3l2.8 5.7l6.2.9l-4.5 4.4l1.1 6.2L12 17.3l-5.6 2.9l1.1-6.2L3 9.6l6.2-.9z' },
    { href: '/spiel', label: 'Aroma-Spiel', short: 'Spiel', icon: 'M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18zM12 3v18M3 12h18' },
    { href: '/compare', label: 'Vergleich', icon: 'M8 4v16M16 4v16M4 8h8M12 16h8', desktopOnly: true },
    { href: '/einstellungen', label: 'Einstellungen', short: 'Mehr', icon: 'M12 8a4 4 0 1 0 0 8a4 4 0 0 0 0-8zM12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1' }
  ];
  const active = (href) => (href === '/' ? page.url.pathname === '/' : page.url.pathname.startsWith(href));
</script>

<header>
  <a class="brand" href="/">Cigarumo</a>
  <nav class="top">
    {#each links as l}
      <a href={l.href} class:active={active(l.href)}>{l.label}</a>
    {/each}
  </nav>
  {#if $loading.length}
    <div class="progress" role="progressbar" aria-label={$loading[0].label}><span></span></div>
  {/if}
</header>

{#if $loading.length}
  <div class="loading-label" aria-live="polite">{$loading.at(-1).label}</div>
{/if}

<main>{@render children()}</main>

<button class="stats-fab" onclick={() => (statsOpen = true)} title="Humidor-Statistik" aria-label="Humidor-Statistik">
  <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20V10M10 20V4M16 20v-7M22 20H2" /></svg>
</button>
{#if statsOpen}<HumidorStats onclose={() => (statsOpen = false)} />{/if}

<nav class="bottom" aria-label="Hauptnavigation">
  {#each links.filter((l) => !l.desktopOnly) as l}
    <a href={l.href} class:active={active(l.href)}>
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d={l.icon} /></svg>
      <span>{l.short ?? l.label}</span>
    </a>
  {/each}
</nav>

<style>
  header {
    position: sticky; top: 0; z-index: 20; background: var(--head); color: var(--head-ink);
    display: flex; align-items: center; justify-content: space-between; gap: 12px;
    padding: calc(env(safe-area-inset-top) + 10px) 16px 10px;
  }
  .brand { font-family: Georgia, serif; font-size: 1.3rem; color: var(--head-ink); text-decoration: none; }
  nav.top { display: flex; gap: 4px; }
  nav.top a { color: var(--head-ink); opacity: 0.8; text-decoration: none; padding: 6px 10px; border-radius: 8px; font-size: 0.95rem; }
  nav.top a.active { background: rgba(255, 255, 255, 0.14); opacity: 1; }

  /* Ladebalken: läuft, solange cigarworld abgefragt wird */
  .progress { position: absolute; left: 0; right: 0; bottom: 0; height: 3px; overflow: hidden; background: rgba(255, 255, 255, 0.12); }
  .progress span { position: absolute; top: 0; bottom: 0; width: 35%; background: var(--accent); animation: slide 1.2s ease-in-out infinite; }
  @keyframes slide { from { left: -35%; } to { left: 100%; } }
  .loading-label {
    position: fixed; z-index: 30; left: 50%; transform: translateX(-50%); top: calc(env(safe-area-inset-top) + 64px);
    background: var(--head); color: var(--head-ink); padding: 6px 14px; border-radius: 999px; font-size: 0.85rem;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.2);
  }

  .stats-fab {
    position: fixed; z-index: 25; left: 18px; bottom: calc(env(safe-area-inset-bottom) + 18px);
    width: 52px; height: 52px; border-radius: 50%; padding: 0; display: grid; place-items: center;
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.25);
  }
  .stats-fab svg { width: 24px; height: 24px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; }

  nav.bottom { display: none; }
  @media (max-width: 700px) {
    nav.top { display: none; }
    nav.bottom {
      display: grid; grid-template-columns: repeat(5, 1fr); position: fixed; z-index: 20; left: 0; right: 0; bottom: 0;
      background: var(--head); padding: 6px 4px calc(env(safe-area-inset-bottom) + 6px);
    }
    nav.bottom a { display: grid; justify-items: center; gap: 2px; color: var(--head-ink); opacity: 0.7; text-decoration: none; font-size: 0.72rem; padding: 4px 0; }
    nav.bottom a.active { opacity: 1; color: var(--accent); }
    .stats-fab { bottom: calc(env(safe-area-inset-bottom) + 78px); left: 12px; width: 46px; height: 46px; }
    nav.bottom svg { width: 24px; height: 24px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; }
  }
</style>
