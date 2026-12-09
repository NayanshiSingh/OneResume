import type { NextConfig } from "next";

const BACKEND_URL = process.env.BACKEND_URL || "http://localhost:8000";

const nextConfig: NextConfig = {
  // Self-contained server build for the Docker image (node server.js).
  output: "standalone",
  // Proxy the API through Next.js so the browser only talks to one origin
  // and the session cookie stays first-party.
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${BACKEND_URL}/api/:path*` }];
  },
};

export default nextConfig;
