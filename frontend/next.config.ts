import { readFileSync } from "node:fs";
import { createHmac } from "node:crypto";
import { resolve } from "node:path";
import type { NextConfig } from "next";

function loadRootSecret(): void {
  if (process.env.ADMIN_ROUTE_SECRET?.trim()) {
    return;
  }
  try {
    const text = readFileSync(resolve(__dirname, "..", ".env"), "utf8");
    for (const line of text.split("\n")) {
      const match = /^ADMIN_ROUTE_SECRET=(.*)$/.exec(line.trim());
      if (match) {
        process.env.ADMIN_ROUTE_SECRET = match[1].trim().replace(/^["']|["']$/g, "");
        return;
      }
    }
  } catch {
    return;
  }
}

function adminSegment(): string {
  loadRootSecret();
  const secret = process.env.ADMIN_ROUTE_SECRET?.trim() ?? "";
  if (secret) {
    return createHmac("sha256", secret).update("thankses-admin-route").digest("hex").slice(0, 24);
  }
  const explicit = process.env.NEXT_PUBLIC_ADMIN_PATH?.trim() ?? "";
  return explicit.replace(/^\/+|\/+$/g, "") || "admin";
}

const admin = adminSegment();

const nextConfig: NextConfig = {
  output: "standalone",
  env: {
    NEXT_PUBLIC_ADMIN_PATH: admin,
  },
  async rewrites() {
    const hidden =
      admin === "admin"
        ? []
        : [
            { source: `/${admin}`, destination: "/admin" },
            { source: `/${admin}/:path*`, destination: "/admin/:path*" },
          ];
    return [{ source: "/claude-workshop", destination: "/w/claude-workshop" }, ...hidden];
  },
};

export default nextConfig;
