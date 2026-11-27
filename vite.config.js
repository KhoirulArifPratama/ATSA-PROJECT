import { defineConfig } from "vite";
import { fileURLToPath, URL } from "node:url";

/**
 * Konfigurasi build ATSA.
 * - base "./" supaya hasil build bisa ditaruh di subfolder hosting mana pun.
 * - alias "@" menunjuk ke folder src agar import tidak berantai "../../..".
 */
export default defineConfig({
  base: "./",
  resolve: {
    alias: {
      "@": fileURLToPath(new URL("./src", import.meta.url)),
    },
  },
  server: {
    port: 5173,
    host: true,
  },
  preview: {
    port: 4173,
  },
  build: {
    outDir: "dist",
    assetsDir: "assets",
    sourcemap: false,
  },
});
