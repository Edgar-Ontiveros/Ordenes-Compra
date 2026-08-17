import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
// En dev, el frontend corre en :5173 y proxya /api al backend FastAPI en :8000.
// En producción, FastAPI sirve el build de dist/ (mismo origen), por lo que no
// se necesita proxy.
export default defineConfig({
    plugins: [react()],
    server: {
        port: 5173,
        proxy: {
            "/api": {
                target: "http://localhost:8000",
                changeOrigin: true,
            },
        },
    },
    build: {
        outDir: "dist",
    },
});
