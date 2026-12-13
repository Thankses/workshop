import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  async rewrites() {
    return [{ source: "/claude-workshop", destination: "/w/claude-workshop" }];
  },
};

export default nextConfig;
