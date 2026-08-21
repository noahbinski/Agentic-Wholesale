/** @type {import('next').NextConfig} */
const applicationApiUrl = process.env.APPLICATION_API_URL ?? "http://127.0.0.1:8000";

const nextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  // Standalone output so the runtime image carries only what it needs, and
  // runs as a non-root user with no package manager present.
  output: "standalone",
  outputFileTracingRoot: new URL("../../", import.meta.url).pathname,
  // Source packages are consumed directly rather than pre-built: one build
  // pipeline, and a change to a primitive is visible without a publish step.
  transpilePackages: ["@wholesale-os/ui", "@wholesale-os/api-client", "@wholesale-os/config-ui-metadata"],

  async rewrites() {
    // Same-origin proxy. The browser never learns the API's address, and no
    // cross-origin credential exchange is needed for cookie-based sessions.
    return [
      { source: "/api/v1/:path*", destination: `${applicationApiUrl}/api/v1/:path*` },
      { source: "/health/:path*", destination: `${applicationApiUrl}/health/:path*` },
    ];
  },

  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "no-referrer" },
          {
            key: "Permissions-Policy",
            value: "geolocation=(), microphone=(), camera=(), payment=(), usb=()",
          },
          // The Content-Security-Policy is set per request in middleware.ts, so
          // each response carries its own script nonce. A static header here
          // would have to allow 'unsafe-inline' instead.
        ],
      },
    ];
  },
};

export default nextConfig;
