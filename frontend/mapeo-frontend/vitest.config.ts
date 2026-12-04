import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react-jsdom'

export default defineConfig({
  plugins: [react],
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: './src/react/tests/setup.ts',
    cache: ['fs'],
  },
})