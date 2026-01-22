import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react-swc'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/chat': 'http://localhost:8000',
      '/interactions': 'http://localhost:8000',
      '/health': 'http://localhost:8000',
      '/log-interaction': 'http://localhost:8000',
      '/edit-interaction': 'http://localhost:8000',
      '/tools': 'http://localhost:8000',
    },
  },
})
