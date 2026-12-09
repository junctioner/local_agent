import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const manifest = JSON.parse(readFileSync(new URL("../manifest.json", import.meta.url), "utf8"));

test("Firefox add-on ID is fixed and not a temporary add-on ID", () => {
  assert.equal(manifest.browser_specific_settings?.gecko?.id, "clea@junctioner.local");
  assert.doesNotMatch(manifest.browser_specific_settings.gecko.id, /@temporary-addon$/);
});

test("Native Host installer derives its allowlist from the manifest ID", () => {
  const installer = readFileSync(new URL("../host/install_native_host.ps1", import.meta.url), "utf8");
  assert.match(installer, /browser_specific_settings\.gecko\.id/);
  assert.match(installer, /allowed_extensions\s*=\s*@\(\$ExtensionId\)/);
  assert.match(installer, /Extension ID mismatch/);
});
