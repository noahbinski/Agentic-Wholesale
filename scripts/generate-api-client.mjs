#!/usr/bin/env node
/**
 * Regenerate the typed API client from the service's own OpenAPI document.
 *
 * The browser/API boundary has exactly one source of truth: the FastAPI service.
 * Hand-written request and response interfaces would be a second one, and they
 * drift silently. CI runs this and fails on any diff.
 */
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, "..");
const generatedDir = join(root, "packages", "api-client", "src", "generated");
const openapiPath = join(generatedDir, "openapi.json");
const schemaPath = join(generatedDir, "schema.ts");

const python = process.env.PYTHON ?? "python";

mkdirSync(generatedDir, { recursive: true });

console.log("• dumping OpenAPI document from services/application_api");
execFileSync(python, [join(root, "scripts", "dump_openapi.py"), openapiPath], {
  stdio: "inherit",
  cwd: root,
});

console.log("• generating TypeScript types");
// The generator's programmatic API, not its CLI shim: `npx.cmd` cannot be
// spawned directly on Windows, and the package's export map rewrites
// `./bin/cli.js` to a file that does not exist.
const { default: openapiTS, astToString } = await import("openapi-typescript");
const ast = await openapiTS(pathToFileURL(openapiPath), { rootTypes: true });
const generated = astToString(ast);

const header = [
  "/**",
  " * GENERATED FILE - DO NOT EDIT.",
  " *",
  " * Source:    services/application_api (FastAPI/Pydantic models)",
  " * Generator: pnpm generate:api  ->  scripts/generate-api-client.mjs",
  " *",
  " * Regenerate rather than editing. CI re-runs the generator and fails on a diff.",
  " */",
  "",
].join("\n");

writeFileSync(schemaPath, header + generated, "utf8");

const document = JSON.parse(readFileSync(openapiPath, "utf8"));
console.log(
  `✓ wrote ${schemaPath} for ${Object.keys(document.paths ?? {}).length} paths`,
);
