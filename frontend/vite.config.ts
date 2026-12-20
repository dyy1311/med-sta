import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  const { MEDSTA_API } = loadEnv(mode, process.cwd(), "MEDSTA_API");
  const target = MEDSTA_API || `http://127.0.0.1:${process.env.MEDSTA_DEV_PORT || "8000"}`;
  return {
    plugins: [react()],
    server: {
      host: "127.0.0.1",
      port: 5173,
      proxy: {
        "/sessions": target,
        "/auth": target,
        "/report": target,
        "/templates": target,
        "/capabilities": target,
        "/export": target,
        "/data": target,
        "/ws": {
          target: target.replace(/^http/, "ws"),
          ws: true,
        },
      },
    },
  };
});
