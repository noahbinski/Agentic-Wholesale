import { type NextRequest, NextResponse } from "next/server";

/**
 * Per-request nonce-based Content Security Policy.
 *
 * A nonce rather than `'unsafe-inline'`: the framework needs to inline a small
 * bootstrap script, and a blanket allowance for inline script would also permit
 * any script an attacker managed to inject into the DOM. Next reads the nonce
 * out of the CSP header on the request and stamps it onto its own scripts, so
 * exactly those are allowed and nothing else is.
 *
 * `'unsafe-eval'` appears in development only, because the dev-mode hot reloader
 * evaluates strings. It is absent from every production response.
 */
export function middleware(request: NextRequest) {
  const nonce = Buffer.from(crypto.randomUUID()).toString("base64");
  const isDev = process.env.NODE_ENV !== "production";

  const csp = [
    "default-src 'self'",
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${isDev ? " 'unsafe-eval'" : ""}`,
    // Tailwind emits a stylesheet; the inline allowance covers the framework's
    // style injection. Styles cannot exfiltrate data the way script can.
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data:",
    "font-src 'self'",
    // No external origin is contactable: no CDN, no analytics, no font host.
    `connect-src 'self'${isDev ? " ws: http://localhost:*" : ""}`,
    "frame-ancestors 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "object-src 'none'",
    "worker-src 'self' blob:",
    ...(isDev ? [] : ["upgrade-insecure-requests"]),
  ].join("; ");

  const requestHeaders = new Headers(request.headers);
  requestHeaders.set("x-nonce", nonce);
  requestHeaders.set("Content-Security-Policy", csp);

  const response = NextResponse.next({ request: { headers: requestHeaders } });
  response.headers.set("Content-Security-Policy", csp);
  return response;
}

export const config = {
  matcher: [
    // Everything except static assets and the API proxy, which the application
    // API secures with its own headers.
    {
      source: "/((?!api|_next/static|_next/image|favicon.ico).*)",
      missing: [
        { type: "header", key: "next-router-prefetch" },
        { type: "header", key: "purpose", value: "prefetch" },
      ],
    },
  ],
};
