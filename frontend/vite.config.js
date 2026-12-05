import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

// Beim Entwickeln (npm run dev) leitet Vite /api und /images an das lokale Backend weiter
export default defineConfig({
  plugins: [sveltekit()],
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/images': 'http://127.0.0.1:8000'
    }
  }
});
