/**
 * Class E: controls that must not exist anywhere in the web source.
 *
 * A static scan rather than a rendered check, because the requirement is that the
 * concept has no representation at all — not that it is hidden behind a
 * permission at runtime.
 */
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, resolve } from "node:path";

import { describe, expect, it } from "vitest";

// Vitest runs with the web app as its working directory. `import.meta.url` is
// not a file URL under the jsdom environment, so paths are resolved from cwd.
const WEB_ROOT = process.cwd();
const REPO_ROOT = resolve(WEB_ROOT, "..", "..");

const SCAN_ROOTS = [
  join(WEB_ROOT, "app"),
  join(WEB_ROOT, "components"),
  join(WEB_ROOT, "lib"),
  join(REPO_ROOT, "packages", "ui", "src"),
  join(REPO_ROOT, "packages", "config-ui-metadata", "src"),
];

function walk(directory: string, out: string[] = []): string[] {
  let entries: string[];
  try {
    entries = readdirSync(directory);
  } catch {
    return out;
  }
  for (const entry of entries) {
    const full = join(directory, entry);
    if (statSync(full).isDirectory()) {
      if (entry === "node_modules" || entry === ".next") continue;
      walk(full, out);
    } else if (/\.tsx?$/.test(entry)) {
      out.push(full);
    }
  }
  return out;
}

async function sourceFiles(): Promise<string[]> {
  return SCAN_ROOTS.flatMap((root) => walk(root));
}

/**
 * Strip prose so the scan matches code, not documentation.
 *
 * This distinction is the whole point. A page that says "there is no bulk send
 * control, and here is why" must pass; an identifier, handler, or route named
 * for one must fail. Comments, string literals, and JSX text are therefore
 * removed before matching, leaving only executable source.
 */
function codeOnly(text: string): string {
  return text
    .replace(/\/\*[\s\S]*?\*\//g, " ") // block comments
    .replace(/(^|[^:])\/\/[^\n]*/g, "$1 ") // line comments
    .replace(/`(?:[^`\\]|\\.)*`/g, " ") // template literals
    .replace(/"(?:[^"\\]|\\.)*"/g, " ") // double-quoted strings
    .replace(/'(?:[^'\\]|\\.)*'/g, " ") // single-quoted strings
    .replace(/>[^<>{}]*</g, "><"); // JSX text nodes
}

async function readAll(): Promise<{ path: string; text: string }[]> {
  const files = await sourceFiles();
  return files.map((path) => ({ path, text: codeOnly(readFileSync(path, "utf8")) }));
}

/** Raw source, for checks that must see string contents too. */
async function readAllRaw(): Promise<{ path: string; text: string }[]> {
  const files = await sourceFiles();
  return files.map((path) => ({ path, text: readFileSync(path, "utf8") }));
}

/**
 * Patterns that would indicate a forbidden control.
 *
 * Each is written to match a *control*, not a mention: the word "override" in a
 * sentence explaining that no override exists is correct and must pass.
 */
const FORBIDDEN_CONTROLS: { label: string; pattern: RegExp }[] = [
  { label: "an override button", pattern: /<button[^>]*>\s*(force|override|ignore|bypass)/i },
  { label: "a proceed-anyway control", pattern: /(proceed|send|run)[- ]anyway/i },
  { label: "a CAPTCHA solver", pattern: /solve[_ ]?captcha|captcha[_ ]?solver|anticaptcha/i },
  { label: "proxy rotation", pattern: /rotate[_ ]?prox(y|ies)|proxy[_ ]?rotation\s*[:=]/i },
  { label: "a bulk send control", pattern: /bulk[_ ]?send|send[_ ]?all|broadcast\(/i },
  { label: "wire or bank detail fields", pattern: /routing[_ ]?number|account[_ ]?number|iban|swift[_ ]?code/i },
  { label: "proof-of-funds generation", pattern: /generate[_ ]?proof[_ ]?of[_ ]?funds|create_pof/i },
  { label: "an audit mutation", pattern: /delete[_ ]?audit|edit[_ ]?audit|update[_ ]?audit/i },
  { label: "an arbitrary actor runner", pattern: /actor_input\s*[:=]|runActor\(|actorId\s*[:=]\s*(input|state)/i },
  { label: "a raise-cap control", pattern: /raise[_ ]?cap|increase[_ ]?ceiling/i },
];

describe("Class E controls are absent from the web source", () => {
  it.each(FORBIDDEN_CONTROLS)("has no $label", async ({ pattern }) => {
    const offenders: string[] = [];
    for (const { path, text } of await readAll()) {
      if (pattern.test(text)) offenders.push(path);
    }
    expect(offenders, `matched in:\n${offenders.join("\n")}`).toEqual([]);
  });
});

describe("no HTML is rendered from untrusted input", () => {
  it("never uses dangerouslySetInnerHTML", async () => {
    const offenders: string[] = [];
    for (const { path, text } of await readAll()) {
      if (text.includes("dangerouslySetInnerHTML")) offenders.push(path);
    }
    expect(offenders, `matched in:\n${offenders.join("\n")}`).toEqual([]);
  });

  it("never evaluates a string as code", async () => {
    const offenders: string[] = [];
    for (const { path, text } of await readAll()) {
      if (/\beval\(|new Function\(/.test(text)) offenders.push(path);
    }
    expect(offenders, `matched in:\n${offenders.join("\n")}`).toEqual([]);
  });
});

describe("no secret ever reaches the browser bundle", () => {
  it("reads no credential from the client environment", async () => {
    const offenders: string[] = [];
    for (const { path, text } of await readAllRaw()) {
      if (/NEXT_PUBLIC_[A-Z_]*(TOKEN|KEY|SECRET|PASSWORD)/.test(text)) offenders.push(path);
    }
    expect(offenders, `matched in:\n${offenders.join("\n")}`).toEqual([]);
  });

  it("contains no literal credential shape", async () => {
    const offenders: string[] = [];
    for (const { path, text } of await readAllRaw()) {
      if (/\bsk-[A-Za-z0-9]{16,}|apify_api_[A-Za-z0-9]{16,}/.test(text)) offenders.push(path);
    }
    expect(offenders, `matched in:\n${offenders.join("\n")}`).toEqual([]);
  });
});

describe("no business constant is duplicated in presentation code", () => {
  it("names no canonical policy value", async () => {
    const forbidden =
      /\b(discount_factor|DISCOUNT_FACTOR|minimum_fee|MINIMUM_FEE|comp_radius|COMP_RADIUS|repair_multiplier|scoring_weights|buyer_depth|earnest_money_max)\b/;
    const offenders: string[] = [];
    for (const { path, text } of await readAll()) {
      if (forbidden.test(text)) offenders.push(path);
    }
    expect(offenders, `matched in:\n${offenders.join("\n")}`).toEqual([]);
  });
});
