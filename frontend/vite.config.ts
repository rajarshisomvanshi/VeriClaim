import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { fileURLToPath, URL } from "node:url";

// All ports/URLs come from the repository-level .env (see ../.env.example).
export default defineConfig(({ mode }) => {
  const env = { ...loadEnv(mode, "..", ""), ...process.env };
  const backendPort = env.BACKEND_PORT ?? "8000";
  const proxyTarget = env.VITE_DEV_PROXY_TARGET || `http://localhost:${backendPort}`;
  const apiPrefix = env.API_PREFIX ?? "/api/v1";

  return {
    envDir: "..",
    plugins: [react(), tailwindcss()],
    resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
    server: {
      host: env.FRONTEND_HOST ?? "0.0.0.0",
      port: Number(env.FRONTEND_PORT ?? 5173),
      strictPort: true,
      // Same-origin requests in development: the browser calls /api/v1/... and Vite forwards them.
      proxy: { [apiPrefix]: { target: proxyTarget, changeOrigin: true } },
    },
  };
});
