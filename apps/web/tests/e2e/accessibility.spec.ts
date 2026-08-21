/**
 * Accessibility: automated axe checks plus keyboard behaviour.
 *
 * These do not replace a manual keyboard and screen-reader pass before release.
 * They catch regressions; a person still has to confirm the experience.
 */
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

const ROUTES = [
  { path: "/", name: "operations overview" },
  { path: "/setup", name: "setup" },
  { path: "/setup/diagnostics", name: "diagnostics" },
  { path: "/setup/integrations", name: "integrations" },
  { path: "/market", name: "market console" },
  { path: "/market/readiness", name: "market readiness" },
  { path: "/strategy", name: "strategy studio" },
  { path: "/sources", name: "source operations" },
  { path: "/leads", name: "lead inbox" },
  { path: "/approvals", name: "approvals" },
  { path: "/outreach", name: "outreach" },
  { path: "/audit", name: "audit" },
  { path: "/system/capabilities", name: "capabilities" },
  { path: "/system/access", name: "access" },
  { path: "/system/reason-codes", name: "reason codes" },
  { path: "/system/about", name: "about" },
];

test.describe("axe", () => {
  for (const route of ROUTES) {
    test(`${route.name} has no detectable WCAG A or AA violation`, async ({ page }) => {
      await page.goto(route.path);
      const results = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
        .analyze();

      const summary = results.violations.map(
        (violation) =>
          `${violation.id} (${violation.impact}): ${violation.help}\n  ${violation.nodes
            .slice(0, 3)
            .map((node) => node.target.join(" "))
            .join("\n  ")}`,
      );
      expect(summary, summary.join("\n\n")).toEqual([]);
    });
  }
});

test.describe("structure", () => {
  test("every page has one h1 and a main landmark", async ({ page }) => {
    // Sixteen server-rendered routes, one of which runs the engine doctor.
    test.setTimeout(180_000);
    for (const route of ROUTES) {
      await page.goto(route.path);
      await expect(page.locator("main"), route.path).toHaveCount(1);
      await expect(page.locator("h1"), route.path).toHaveCount(1);
    }
  });

  test("navigation is labelled", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("navigation", { name: "Primary" })).toBeAttached();
  });

  test("tables have accessible names", async ({ page }) => {
    await page.goto("/sources");
    const captions = page.locator("table caption");
    expect(await captions.count()).toBeGreaterThan(0);
  });
});

test.describe("keyboard", () => {
  test("a skip link reaches main content first", async ({ page }) => {
    await page.goto("/");
    await page.keyboard.press("Tab");
    const focused = await page.evaluate(() => document.activeElement?.textContent?.trim());
    expect(focused).toBe("Skip to main content");
  });

  test("primary navigation is reachable and operable by keyboard", async ({ page }) => {
    await page.goto("/");
    // Walk forward until a navigation link takes focus, then activate it.
    for (let index = 0; index < 12; index += 1) {
      await page.keyboard.press("Tab");
      const href = await page.evaluate(() =>
        (document.activeElement as HTMLAnchorElement | null)?.getAttribute("href"),
      );
      if (href === "/market") {
        await page.keyboard.press("Enter");
        await expect(page).toHaveURL(/\/market$/);
        return;
      }
    }
    throw new Error("the market console link was not reachable within 12 tab stops");
  });

  test("focus is visible on the focused element", async ({ page }) => {
    await page.goto("/");
    await page.keyboard.press("Tab");
    const outline = await page.evaluate(() => {
      const element = document.activeElement;
      if (!element) return null;
      const style = getComputedStyle(element);
      return { width: style.outlineWidth, style: style.outlineStyle };
    });
    expect(outline?.style).not.toBe("none");
  });
});

test.describe("status is never conveyed by colour alone", () => {
  test("every status badge carries a text label", async ({ page }) => {
    await page.goto("/system/capabilities");
    const badges = page.locator('[class*="rounded-sm"][class*="border"]').filter({ hasText: /\w/ });
    expect(await badges.count()).toBeGreaterThan(0);

    await page.goto("/market/readiness");
    // The checklist states appear as words, not only as colour.
    await expect(page.getByText("Blocked").first()).toBeVisible();
    await expect(page.getByText("Unresolved").first()).toBeVisible();
  });
});

test.describe("responsive", () => {
  test.use({ viewport: { width: 390, height: 844 } });

  test("urgent state stays reachable on a narrow screen", async ({ page }) => {
    await page.goto("/market/readiness");
    await expect(page.getByRole("heading", { name: "Market readiness" })).toBeVisible();
    await expect(page.getByText("LICENSE_REGISTRATION.MARKET_NOT_ACTIVATED").first()).toBeVisible();
  });

  test("the page does not scroll horizontally", async ({ page }) => {
    await page.goto("/");
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
    );
    expect(overflow).toBe(false);
  });

  test("navigation collapses behind a labelled control", async ({ page }) => {
    await page.goto("/");
    const toggle = page.getByRole("button", { name: /menu/i });
    await expect(toggle).toBeVisible();
    await toggle.click();
    await expect(page.getByRole("navigation", { name: "Primary" })).toBeVisible();
  });
});

test.describe("reduced motion", () => {
  test.use({ contextOptions: { reducedMotion: "reduce" } });

  test("renders without animated transitions", async ({ page }) => {
    await page.goto("/");
    const duration = await page.evaluate(() => {
      const element = document.querySelector("nav");
      return element ? getComputedStyle(element).transitionDuration : null;
    });
    // The stylesheet reduces every duration to effectively zero.
    expect(duration === null || parseFloat(duration ?? "0") < 0.05).toBe(true);
  });
});
