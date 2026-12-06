import { defineConfig } from 'vitest/config'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
import { viteSingleFile } from 'vite-plugin-singlefile'
import type { ProxyOptions } from 'vite'
import { readFileSync } from 'node:fs'

const licenses = ['vue', 'tailwindcss', '@lucide/vue'].map(name =>
  `=== ${name} ===\n${readFileSync(new URL(`./node_modules/${name}/LICENSE`, import.meta.url), 'utf8')}`,
).join('\n\n')

const proxy: Record<string, string | ProxyOptions> = {
  '/api': {
    target: 'http://127.0.0.1:8765',
    changeOrigin: true,
    configure(server) {
      server.on('proxyReq', request => request.setHeader('Origin', 'http://127.0.0.1:8765'))
    },
  },
  '/reports': 'http://127.0.0.1:8765',
}

export default defineConfig({
  plugins: [vue(), tailwindcss(), {
    name: 'third-party-notices',
    transformIndexHtml(html) {
      const payload = JSON.stringify(licenses).replace(/</g, '\\u003c')
      return html.replace('</head>', `<script id="third-party-licenses" type="application/json">${payload}</script></head>`)
    },
    generateBundle() {
      this.emitFile({ type: 'asset', fileName: 'THIRD_PARTY_LICENSES.txt', source: licenses })
    },
  }, viteSingleFile()],
  build: {
    outDir: '../web',
    emptyOutDir: true,
    target: 'es2022',
  },
  server: {
    port: 5173,
    strictPort: true,
    proxy,
  },
  preview: { port: 4173, strictPort: true, proxy },
  test: {
    environment: 'happy-dom',
    include: ['tests/**/*.test.ts'],
    restoreMocks: true,
    clearMocks: true,
  },
})
