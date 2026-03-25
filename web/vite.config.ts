import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    // 5173/5174 常被其他本地项目占用；SkillHub 固定用独立端口避免误开成别的站
    port: 5180,
    strictPort: true,
    proxy: {
      "/api": {
        target: "http://localhost:8100",
        changeOrigin: true,
      },
    },
  },
  build: {
    /** 避免把 recharts / framer-motion 打成独立 vendor 导致 index.html 对其 modulepreload（首屏误拉取） */
    modulePreload: {
      resolveDependencies: (filename, deps) => {
        return deps.filter(
          (d) =>
            !d.includes("vendor-recharts") &&
            !d.includes("vendor-framer-motion") &&
            !d.includes("node_modules/recharts") &&
            !d.includes("node_modules/framer-motion"),
        );
      },
    },
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes("node_modules/recharts")) {
            return "vendor-recharts";
          }
          if (id.includes("node_modules/framer-motion")) {
            return "vendor-framer-motion";
          }
          return undefined;
        },
      },
    },
    chunkSizeWarningLimit: 700,
  },
});
