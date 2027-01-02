import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  /* config options here */
  // Tauri builds (which set TAURI_ENV_PLATFORM) need a static export;
  // normal builds keep SSR/server features for `next start` and Docker.
  // cacheComponents/partialPrefetching are SSR-only and incompatible with export.
  output: process.env.TAURI_ENV_PLATFORM ? "export" : undefined,
  cacheComponents: !process.env.TAURI_ENV_PLATFORM,
  partialPrefetching: !process.env.TAURI_ENV_PLATFORM,
  reactCompiler: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
