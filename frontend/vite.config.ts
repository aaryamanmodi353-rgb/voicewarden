import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { rmSync } from 'node:fs'
import { fileURLToPath, URL } from 'node:url'
import { resolve } from 'node:path'

export default defineConfig({
  plugins: [
    react(),
    {
      name: 'exclude-development-msw-worker',
      closeBundle() {
        rmSync(resolve('dist/mockServiceWorker.js'), { force: true })
      },
    },
  ],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  server: {
    host: '0.0.0.0',
    port: 5173,
    proxy: {
      '/v1': 'http://localhost:8000',
      '/healthz': 'http://localhost:8000',
      '/readyz': 'http://localhost:8000',
      '/metrics': 'http://localhost:8000',
    },
  },
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    sourcemap: false,
    rollupOptions: {
      onwarn(warning, defaultHandler) {
        const isZodAnnotationNotice =
          warning.message.includes('contains an annotation that Rollup cannot interpret') &&
          /node_modules[\\/]zod[\\/]/.test(warning.id ?? '')

        if (isZodAnnotationNotice) return
        defaultHandler(warning)
      },
      output: {
        manualChunks: {
          charts: ['recharts'],
          query: ['@tanstack/react-query', '@tanstack/react-table'],
          radix: [
            '@radix-ui/react-dialog',
            '@radix-ui/react-dropdown-menu',
            '@radix-ui/react-select',
            '@radix-ui/react-tabs',
          ],
        },
      },
    },
  },
})
