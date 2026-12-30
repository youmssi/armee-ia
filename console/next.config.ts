import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Tailwind v4 is compiled by Turbopack (the default bundler) via its CSS loader.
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
