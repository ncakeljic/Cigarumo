import adapter from '@sveltejs/adapter-static';

export default {
  kit: {
    // Single-Page-App: das Backend liefert index.html für alle Seiten aus
    adapter: adapter({ fallback: 'index.html' })
  }
};
