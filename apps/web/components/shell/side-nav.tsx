"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useId, useState } from "react";

import { NAVIGATION } from "@/lib/navigation";

/**
 * Primary navigation.
 *
 * Destinations whose capability is missing stay visible and stay reachable: the
 * page they lead to explains what is absent and how to connect it. Hiding them
 * would leave an operator unable to discover what the system could do, and a
 * greyed-out link would suggest a permission they might obtain.
 */
export function SideNav({ usableCapabilities }: { usableCapabilities: string[] }) {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const navId = useId();
  const usable = new Set(usableCapabilities);

  return (
    <>
      <button
        type="button"
        className="fixed top-2 left-2 z-30 rounded-sm border border-line bg-surface px-3 py-1.5 text-meta font-medium text-ink lg:hidden"
        aria-expanded={open}
        aria-controls={navId}
        onClick={() => setOpen((value) => !value)}
      >
        {open ? "Close menu" : "Menu"}
      </button>

      <nav
        id={navId}
        aria-label="Primary"
        className={[
          "fixed inset-y-0 left-0 z-20 w-60 shrink-0 overflow-y-auto border-r border-line bg-surface",
          "lg:sticky lg:top-0 lg:z-0 lg:h-screen lg:translate-x-0",
          open ? "translate-x-0" : "-translate-x-full",
          "transition-transform duration-150",
        ].join(" ")}
      >
        <div className="border-b border-line px-4 py-4">
          <p className="text-body font-semibold text-ink">Agentic Wholesale</p>
          <p className="mt-0.5 text-meta text-ink-secondary">Operator console</p>
        </div>

        <div className="px-2 py-3">
          {NAVIGATION.map((group) => (
            <div key={group.label} className="mb-4 last:mb-0">
              <h2 className="px-2 pb-1 text-meta font-semibold tracking-wide text-ink-tertiary uppercase">
                {group.label}
              </h2>
              <ul>
                {group.items.map((item) => {
                  const active =
                    item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
                  const unavailable = Boolean(item.capability && !usable.has(item.capability));
                  return (
                    <li key={item.href}>
                      <Link
                        href={item.href}
                        aria-current={active ? "page" : undefined}
                        onClick={() => setOpen(false)}
                        className={[
                          "flex items-center justify-between gap-2 rounded-sm px-2 py-1.5",
                          active
                            ? "bg-action-subtle font-medium text-action"
                            : "text-ink hover:bg-surface-sunken",
                        ].join(" ")}
                      >
                        <span className="truncate">{item.label}</span>
                        {unavailable ? (
                          <span
                            className="shrink-0 rounded-sm border border-line px-1 text-meta text-ink-tertiary"
                            title={`Requires ${item.capability}, which is not available in this installation.`}
                          >
                            <span aria-hidden="true">○</span>
                            <span className="wos-sr-only">
                              Not configured. Requires {item.capability}.
                            </span>
                          </span>
                        ) : null}
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
        </div>

        <p className="border-t border-line px-4 py-3 text-meta text-ink-tertiary">
          A destination marked ○ needs an adapter this installation does not have. Opening it
          explains which one.
        </p>
      </nav>

      {open ? (
        <button
          type="button"
          aria-label="Close navigation"
          className="fixed inset-0 z-10 bg-ink/20 lg:hidden"
          onClick={() => setOpen(false)}
        />
      ) : null}
    </>
  );
}
