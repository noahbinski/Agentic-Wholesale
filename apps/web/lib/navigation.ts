/**
 * The navigation model.
 *
 * Each destination declares the capability it needs. The shell uses that to mark
 * a surface as unavailable *before* the operator navigates, so a click leads to
 * an explanation rather than a surprise - and never to a page that quietly shows
 * nothing.
 */

export interface NavItem {
  label: string;
  href: string;
  /** Capability required for this surface to hold real data. */
  capability?: string;
  /** Surface contract number in app/SURFACES.md, where one applies. */
  surface?: number;
  description: string;
}

export interface NavGroup {
  label: string;
  items: NavItem[];
}

export const NAVIGATION: NavGroup[] = [
  {
    label: "Overview",
    items: [
      {
        label: "Operations overview",
        href: "/",
        description: "Installation health, market status, and what needs a human now.",
      },
    ],
  },
  {
    label: "Setup and readiness",
    items: [
      {
        label: "Setup",
        href: "/setup",
        description: "Milestones derived from live capability, not a stored flag.",
      },
      {
        label: "Diagnostics",
        href: "/setup/diagnostics",
        capability: "ENGINE_DOCTOR",
        description: "Workspace consistency, schemas, gates, and engine version.",
      },
      {
        label: "Integrations",
        href: "/setup/integrations",
        description: "Connectors, credentials, and non-mutating connection tests.",
      },
    ],
  },
  {
    label: "Market and strategy",
    items: [
      {
        label: "Market console",
        href: "/market",
        capability: "CONFIG_READ",
        surface: 1,
        description: "Activation status, readiness checklist, and the configuration hash.",
      },
      {
        label: "Readiness",
        href: "/market/readiness",
        capability: "CONFIG_READ",
        surface: 1,
        description: "Every dependency, its evidence, and its owner.",
      },
      {
        label: "Strategy studio",
        href: "/strategy",
        capability: "CONFIG_DRAFT_WRITE",
        description: "Author, validate, diff, and version your own configuration.",
      },
    ],
  },
  {
    label: "Sources",
    items: [
      {
        label: "Source operations",
        href: "/sources",
        capability: "CONFIG_READ",
        surface: 2,
        description: "Rights, purposes, promotion state, and the gate decision per purpose.",
      },
      {
        label: "Runs",
        href: "/sources/runs",
        capability: "DATABASE_READ",
        surface: 2,
        description: "Run lifecycle, spend, hashes, and contract tests.",
      },
      {
        label: "Quarantine",
        href: "/sources/quarantine",
        capability: "DATABASE_READ",
        surface: 2,
        description: "Whole-batch holds with schema diffs and release review.",
      },
    ],
  },
  {
    label: "Pipeline",
    items: [
      {
        label: "Lead inbox",
        href: "/leads",
        capability: "DATABASE_READ",
        surface: 3,
        description: "One row per canonical property, with source conflict preserved.",
      },
      {
        label: "Deals",
        href: "/deals",
        capability: "DATABASE_READ",
        surface: 4,
        description: "The twelve-tab deal record.",
      },
      {
        label: "Approvals",
        href: "/approvals",
        capability: "DATABASE_READ",
        description: "Human decisions bound to exact artifact hashes.",
      },
    ],
  },
  {
    label: "Engagement",
    items: [
      {
        label: "Outreach queue",
        href: "/outreach",
        capability: "HUMAN_SEND_ADAPTER",
        surface: 6,
        description: "Eligibility, drafts, disclosures, approval, and opt-out.",
      },
      {
        label: "Buyers",
        href: "/buyers",
        capability: "DATABASE_READ",
        surface: 8,
        description: "Buyer graph, liquidity, and disposition.",
      },
      {
        label: "Transactions",
        href: "/transactions",
        capability: "DATABASE_READ",
        surface: 9,
        description: "Title, diligence, funding, wire controls, and closing.",
      },
    ],
  },
  {
    label: "Evidence",
    items: [
      {
        label: "Audit and trace",
        href: "/audit",
        capability: "AUDIT_READ",
        surface: 10,
        description: "The chain from any displayed value back to its source.",
      },
    ],
  },
  {
    label: "System",
    items: [
      {
        label: "Capabilities",
        href: "/system/capabilities",
        description: "Every capability, its exact state, and what it costs you.",
      },
      {
        label: "Access",
        href: "/system/access",
        description: "Roles, the permission matrix, and separation-of-duties pairs.",
      },
      {
        label: "Reason codes",
        href: "/system/reason-codes",
        description: "The enumerated taxonomy, read from its canonical file.",
      },
      {
        label: "About",
        href: "/system/about",
        description: "Versions, workspace, runtime mode, and what is not connected.",
      },
    ],
  },
];

export function findNavItem(pathname: string): NavItem | undefined {
  let best: NavItem | undefined;
  for (const group of NAVIGATION) {
    for (const item of group.items) {
      if (pathname === item.href) return item;
      if (item.href !== "/" && pathname.startsWith(item.href)) {
        if (!best || item.href.length > best.href.length) best = item;
      }
    }
  }
  return best;
}

export interface Crumb {
  label: string;
  href: string;
}

export function breadcrumbs(pathname: string): Crumb[] {
  const segments = pathname.split("/").filter(Boolean);
  const crumbs: Crumb[] = [{ label: "Overview", href: "/" }];
  let href = "";
  for (const segment of segments) {
    href += `/${segment}`;
    const item = findNavItem(href);
    crumbs.push({
      label: item?.href === href ? item.label : titleise(segment),
      href,
    });
  }
  return crumbs;
}

function titleise(segment: string): string {
  return segment
    .replace(/[-_]/g, " ")
    .replace(/^./, (c) => c.toUpperCase());
}
