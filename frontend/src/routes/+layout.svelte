<script>
  import '../app.css';
  import { page } from '$app/state';
  let { children } = $props();

  const links = [
    { href: '/', label: 'Sammlung' },
    { href: '/add', label: 'Hinzufügen' },
    { href: '/compare', label: 'Vergleich' }
  ];
</script>

<header>
  <a class="brand" href="/">Cigarumo</a>
  <nav>
    {#each links as l}
      <a href={l.href} class:active={page.url.pathname === l.href}>{l.label}</a>
    {/each}
  </nav>
</header>

<main>{@render children()}</main>

<style>
  header {
    position: sticky; top: 0; z-index: 10; background: var(--head); color: #f3e7d3;
    display: flex; align-items: center; justify-content: space-between; gap: 12px;
    padding: calc(env(safe-area-inset-top) + 10px) 16px 10px;
  }
  .brand { font-family: Georgia, serif; font-size: 1.3rem; color: #f3e7d3; text-decoration: none; }
  nav { display: flex; gap: 4px; }
  nav a { color: #e5d3b8; text-decoration: none; padding: 6px 10px; border-radius: 8px; font-size: 0.95rem; }
  nav a.active { background: rgba(255, 255, 255, 0.14); color: #fff; }
</style>
