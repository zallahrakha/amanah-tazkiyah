/** @type {import('next').NextConfig} */
const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/v1";

const nextConfig = {
  async rewrites() {
    // Proxy /api/* to the FastAPI backend so the browser hits same-origin.
    return [{ source: "/api/:path*", destination: `${API_BASE}/:path*` }];
  },
};

export default nextConfig;
