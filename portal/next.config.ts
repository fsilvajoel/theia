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
