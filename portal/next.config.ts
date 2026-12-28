import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  // O destino é lido no `next build`: mudar API_INTERNA exige outro build.
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${process.env.API_INTERNA || "http://localhost:8000"}/api/:path*`,
      },
    ];
  },
  async headers() {
    return [
      // O navegador sempre confere se o service worker mudou.
      {
        source: "/sw.js",
        headers: [{ key: "Cache-Control", value: "no-cache" }],
      },
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          // Ninguém embute a Tehia em outra página para roubar um toque.
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Content-Security-Policy", value: "frame-ancestors 'none'" },
        ],
      },
    ];
  },
  cacheComponents: true,
  partialPrefetching: true,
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
