import path from 'path';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(() => {
    return {
      server: {
        port: 3000,
        host: 'localhost',
        strictPort: true,
        allowedHosts: ['.e2b.app'],
        // Only the Vite server talks to the local backend. The browser uses
        // same-origin /api URLs, including in a remote live preview.
        proxy: { '/api': 'http://127.0.0.1:8000' },
      },
      preview: {
        host: 'localhost',
        port: 3000,
        strictPort: true,
        proxy: { '/api': 'http://127.0.0.1:8000' },
      },
      plugins: [react()],
      resolve: {
        alias: {
          '@': path.resolve(__dirname, '.'),
        }
      }
    };
});
