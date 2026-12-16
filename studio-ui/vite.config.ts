/// <reference types="vitest" />
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { fileURLToPath, URL } from "node:url";

// Dev: run `python -m studio serve --dev --no-browser` (token "dev") and `npm run dev`.
export default defineConfig({
  plugins: [react()],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  server: {
    port: 5173,
    proxy: {
      "/api": { target: "http://127.0.0.1:8765", ws: true, changeOrigin: false },
    },
  },
  // Keep real identifier names in the production bundle so an error reads "patchPage is not a function",
  // not "r is not a function". It's a local app, so the extra size doesn't matter.
  esbuild: { minifyIdentifiers: false, keepNames: true },
  build: {
    outDir: "dist",
    sourcemap: true,
    chunkSizeWarningLimit: 4000,
    rollupOptions: {
      output: {
        manualChunks: {
          three: ["three", "@react-three/fiber", "@react-three/drei", "urdf-loader"],
          pdf: ["pdfjs-dist"],
          editor: ["@uiw/react-codemirror", "@codemirror/lang-markdown", "@codemirror/lang-python"],
          charts: ["recharts"],
          markdown: ["react-markdown", "remark-gfm", "remark-math", "rehype-katex", "katex"],
        },
      },
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    include: ["src/**/*.test.{ts,tsx}"],
    css: false,
    globals: true,
  },
});
