/**
 * The properties that make this interface truthful, verified end to end.
 *
 * Each scenario maps to a requirement in the build plan's E2E list. They run
 * against synthetic demo data with no credentials and no external calls.
 */
import { expect, test } from "@playwright/test";

test.describe("fresh installation", () => {
  test("says nothing is configured rather than implying readiness", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "Operations overview" })).toBeVisible();
    await expect(
      page.getByText(/No market, source, outreach, or offer capability is active/),
    ).toBeVisible();
  });

  test("marks demo data as synthetic in a persistent banner", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByText(/Every record shown is fabricated/)).toBeVisible();
    await expect(page.getByText(/no route can reach an external service/)).toBeVisible();
  });

  test("marks the development identity as not a real user", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByText(/Development identity/)).toBeVisible();
    await expect(page.getByText(/refused entirely when APP_ENV=production/)).toBeVisible();
  });
});

test.describe("capability honesty", () => {
  test("distinguishes a missing adapter from a policy block", async ({ page }) => {
    await page.goto("/system/capabilities");
    await expect(page.getByText("An adapter is missing. The remedy is installation work.").first()).toBeVisible();
    await expect(page.getByText("A rule refused this. There is a reason code and an owner.").first()).toBeVisible();
  });

  test("an unavailable surface explains itself rather than showing an empty list", async ({ page }) => {
    await page.goto("/approvals");
    await expect(page.getByText(/is not showing an empty list/)).toBeVisible();
    await expect(page.getByText(/Not configured/).first()).toBeVisible();
    // No table of zero rows.
    await expect(page.locator("table")).toHaveCount(0);
  });

  test("names the required adapter and remediation", async ({ page }) => {
    await page.goto("/approvals");
    await expect(page.getByText(/Restart in local connected mode/)).toBeVisible();
  });
});

test.describe("market readiness", () => {
  test("shows the engine's reason codes, not a generic failure", async ({ page }) => {
    await page.goto("/market/readiness");
    await expect(page.getByText("LICENSE_REGISTRATION.MARKET_NOT_ACTIVATED").first()).toBeVisible();
    await expect(page.getByText("Primary reason")).toBeVisible();
    await expect(page.getByText(/market status is 'DRAFT', not APPROVED/)).toBeVisible();
    await expect(page.getByText(/something went wrong/i)).toHaveCount(0);
  });

  test("renders no activation control", async ({ page }) => {
    await page.goto("/market/readiness");
    await expect(page.getByRole("button", { name: /activate/i })).toHaveCount(0);
    await expect(page.getByText(/No control is rendered to activate this market/)).toBeVisible();
  });

  test("reports unresolved as blocked rather than blank", async ({ page }) => {
    await page.goto("/market/readiness");
    await expect(page.getByText("Unresolved").first()).toBeVisible();
    await expect(page.getByText(/A footprint that names nothing includes nothing/)).toBeVisible();
  });

  test("shows the governing policy path and version", async ({ page }) => {
    await page.goto("/market/readiness");
    await expect(page.getByText("_config/market/target_market.yaml").first()).toBeVisible();
  });
});

test.describe("source governance", () => {
  test("an unresolved Actor cannot be executed and says why", async ({ page }) => {
    await page.goto("/sources");
    await expect(page.getByText("Unresolved identity")).toBeVisible();
    await expect(page.getByText("SOURCE_RIGHTS.ACTOR_UNRESOLVED").first()).toBeVisible();
    await expect(page.getByRole("button", { name: /run/i })).toHaveCount(0);
  });

  test("offers no arbitrary Actor runner", async ({ page }) => {
    await page.goto("/sources");
    await expect(page.getByText(/An arbitrary Actor runner does not exist/)).toBeVisible();
    await expect(page.getByRole("textbox")).toHaveCount(0);
  });

  test("never mentions block circumvention as an option", async ({ page }) => {
    await page.goto("/sources");
    const body = (await page.textContent("body")) ?? "";
    // The concept appears only as an explicit statement of absence.
    expect(body).toContain("do not appear anywhere in this interface");
    expect(body).not.toMatch(/rotate proxy|solve captcha/i);
  });

  test("reports unknown operational values as unknown, not zero", async ({ page }) => {
    await page.goto("/sources");
    await expect(page.getByText("unknown").first()).toBeVisible();
    await expect(page.getByText(/which is not connected/).first()).toBeVisible();
  });
});

test.describe("lead inbox", () => {
  test("preserves source disagreement", async ({ page }) => {
    await page.goto("/leads");
    await expect(page.getByText("Sources disagree").first()).toBeVisible();
    await expect(page.getByText("$289,000")).toBeVisible();
    await expect(page.getByText("$284,900")).toBeVisible();
    await expect(page.getByText("DATA_QUALITY.SOURCE_CONFLICT_UNRESOLVED")).toBeVisible();
  });

  test("renders a hypothesis distinctly from a fact", async ({ page }) => {
    await page.goto("/leads");
    await expect(page.getByText("Hypotheses — not evidence")).toBeVisible();
    await expect(page.getByText(/Never an input to a calculation/).first()).toBeVisible();
  });

  test("shows no score when a hard gate failed, and explains the absence", async ({ page }) => {
    await page.goto("/leads");
    await expect(page.getByText("No score").first()).toBeVisible();
    await expect(page.getByText(/Absent is not zero/)).toBeVisible();
  });

  test("keeps a blocked lead visible with its reason", async ({ page }) => {
    await page.goto("/leads");
    await expect(page.getByText("Blocked, and still listed").first()).toBeVisible();
    await expect(page.getByText("IDENTITY_AUTHORITY.PROPERTY_IDENTITY_UNRESOLVED").first()).toBeVisible();
  });

  test("shows an unknown value as unestablished, never as an optimistic default", async ({ page }) => {
    await page.goto("/leads");
    await expect(page.getByText("Not established").first()).toBeVisible();
    await expect(page.getByText(/An unknown ARV is not an optimistic one/)).toBeVisible();
  });

  test("marks DO_NOT_CONTACT as absorbing", async ({ page }) => {
    await page.goto("/leads");
    await expect(page.getByText("DO_NOT_CONTACT (absorbing)")).toBeVisible();
  });

  test("offers no filter on a protected characteristic", async ({ page }) => {
    await page.goto("/leads");
    await expect(page.getByText(/There is no filter, sort, or column based on a protected/)).toBeVisible();
    const body = (await page.textContent("body")) ?? "";
    expect(body).not.toMatch(/filter by (race|ethnicity|religion|national origin)/i);
  });
});

test.describe("outreach", () => {
  test("renders no send control and no opt-out control it cannot honour", async ({ page }) => {
    await page.goto("/outreach");
    await expect(page.getByRole("button", { name: /send/i })).toHaveCount(0);
    await expect(page.getByText(/Nothing can be sent from this installation/)).toBeVisible();
    await expect(page.getByText(/a control that appeared to work while recording nothing/)).toBeVisible();
  });

  test("states that bulk send does not exist", async ({ page }) => {
    await page.goto("/outreach");
    await expect(page.getByText(/Bulk send does not exist in this system/)).toBeVisible();
  });
});

test.describe("transactions", () => {
  test("never renders wire or bank details", async ({ page }) => {
    await page.goto("/transactions");
    const body = (await page.textContent("body")) ?? "";
    expect(body).not.toMatch(/routing number|account number|IBAN|SWIFT/i);
    await expect(page.getByText(/does not store wire or bank details/)).toBeVisible();
  });
});

test.describe("configuration studio", () => {
  test("ships a blank, draft configuration rather than an approved strategy", async ({ page }) => {
    await page.goto("/strategy");
    await expect(page.getByText(/Nothing here ships pre-approved/)).toBeVisible();
    await expect(page.getByText("Activation dependency").first()).toBeVisible();
  });

  test("refuses to open a draft on a protected file", async ({ page }) => {
    await page.goto("/strategy");
    await expect(page.getByText("Protected").first()).toBeVisible();
    await expect(
      page.getByText(/Changes to this file go through counsel review, not a form/).first(),
    ).toBeVisible();
  });

  test("displays protected behaviour without offering a toggle", async ({ page }) => {
    await page.goto("/strategy");
    await expect(page.getByText("Never-granted tool capabilities")).toBeVisible();
    await expect(page.locator('input[type="checkbox"]')).toHaveCount(0);
  });
});

test.describe("cross-cutting", () => {
  test("no page offers a hard-gate override", async ({ page }) => {
    for (const route of ["/", "/market/readiness", "/sources", "/leads", "/approvals"]) {
      await page.goto(route);
      const body = (await page.textContent("body")) ?? "";
      expect(body, route).not.toMatch(/override this gate|proceed anyway|ignore gate/i);
    }
  });

  test("no credential value appears in any page", async ({ page }) => {
    for (const route of ["/setup/integrations", "/system/about", "/"]) {
      await page.goto(route);
      const body = (await page.textContent("body")) ?? "";
      expect(body, route).not.toMatch(/apify_api_[A-Za-z0-9]{8,}|sk-[A-Za-z0-9]{16,}/);
    }
  });

  test("serves a nonce-based content security policy", async ({ page }) => {
    const response = await page.goto("/");
    const csp = response?.headers()["content-security-policy"] ?? "";
    expect(csp).toContain("nonce-");
    expect(csp).toContain("frame-ancestors 'none'");
    expect(csp).toContain("object-src 'none'");
  });
});
