import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  // The repository owns its area guidance; keep the CLI from rewriting AGENTS.md.
  agentRules: false,
  devIndicators: {
    position: "bottom-right",
  },
  experimental: {
    agentUpgrade: false,
  },
};

export default nextConfig;
