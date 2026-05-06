import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({plugins:[react()],server:{proxy:{'/auth':'http://localhost:8000','/stocks':'http://localhost:8000','/signals':'http://localhost:8000','/pipeline':'http://localhost:8000'}}})
