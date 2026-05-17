import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  images: {
    unoptimized: true,
    remotePatterns: [
      // ── Amazon CDN ──────────────────────────────────────────────
      { protocol: "https", hostname: "m.media-amazon.com", pathname: "/**" },
      { protocol: "https", hostname: "images-eu.ssl-images-amazon.com", pathname: "/**" },
      { protocol: "https", hostname: "images-na.ssl-images-amazon.com", pathname: "/**" },
      { protocol: "https", hostname: "*.media-amazon.com", pathname: "/**" },
      // ── Flipkart CDN ────────────────────────────────────────────
      { protocol: "https", hostname: "rukminim1.flixcart.com", pathname: "/**" },
      { protocol: "https", hostname: "rukminim2.flixcart.com", pathname: "/**" },
      { protocol: "https", hostname: "*.flixcart.com", pathname: "/**" },
      // ── Myntra CDN ──────────────────────────────────────────────
      { protocol: "https", hostname: "assets.myntassets.com", pathname: "/**" },
      { protocol: "https", hostname: "*.myntassets.com", pathname: "/**" },
      // ── Ajio CDN ────────────────────────────────────────────────
      { protocol: "https", hostname: "assets.ajio.com", pathname: "/**" },
      { protocol: "https", hostname: "*.ajiostatic.com", pathname: "/**" },
      { protocol: "https", hostname: "adn-static1.nykaa.com", pathname: "/**" },
      // ── Meesho CDN ──────────────────────────────────────────────
      { protocol: "https", hostname: "images.meesho.com", pathname: "/**" },
      { protocol: "https", hostname: "*.meeshocdn.com", pathname: "/**" },
      // ── Unsplash (for trending/fallback) ────────────────────────
      { protocol: "https", hostname: "images.unsplash.com", pathname: "/**" },
    ],
  },
};

export default nextConfig;
