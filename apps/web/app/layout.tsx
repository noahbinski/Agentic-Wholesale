import type { Metadata } from "next";

import { getCapabilities } from "@wholesale-os/api-client";

import { ContextBar } from "@/components/shell/context-bar";
import { SideNav } from "@/components/shell/side-nav";
import { load, serverOptions } from "@/lib/api";

import "./globals.css";

export const metadata: Metadata = {
  title: "Agentic Wholesale — Operator console",
  description:
    "Operator console for a human-governed wholesaling operating system. Renders canonical state; never re-decides it.",
  robots: { index: false, follow: false },
};

// Operational state is never prerendered. A cached approval or a cached
// eligibility decision is worse than a slow page.
export const dynamic = "force-dynamic";

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  const capabilities = await load(getCapabilities(serverOptions()));
  const usable = capabilities.ok
    ? capabilities.data.capabilities
        .filter((c) => c.state === "AVAILABLE" || c.state === "DEGRADED")
        .map((c) => c.capability)
    : [];

  return (
    <html lang="en">
      <body>
        <a
          href="#main"
          className="wos-sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-40 focus:rounded-sm focus:border focus:border-line focus:bg-surface focus:px-3 focus:py-2"
        >
          Skip to main content
        </a>

        <div className="flex min-h-screen">
          <SideNav usableCapabilities={usable} />

          <div className="flex min-w-0 flex-1 flex-col">
            <ContextBar />
            <main id="main" className="min-w-0 flex-1 px-4 py-6 lg:px-8">
              <div className="mx-auto w-full max-w-[1600px]">{children}</div>
            </main>
            <footer className="border-t border-line px-4 py-3 text-meta text-ink-tertiary lg:px-8">
              This console renders canonical records. It performs no calculation of its own, and it
              exposes no control for an action the system does not permit.
            </footer>
          </div>
        </div>
      </body>
    </html>
  );
}
