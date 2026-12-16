import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import path from "node:path";
import test from "node:test";

const require = createRequire(import.meta.url);
const canonicalizeModule = require("canonicalize");
const canonicalize = typeof canonicalizeModule === "function"
  ? canonicalizeModule
  : canonicalizeModule.default ?? canonicalizeModule.canonicalize;
if (typeof canonicalize !== "function") {
  throw new TypeError("canonicalize package did not expose a callable canonicalizer");
}
const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

function u64(value) {
  const result = Buffer.alloc(8);
  result.writeBigUInt64BE(BigInt(value));
  return result;
}

function semanticFingerprint(canonicalBytes) {
  const prefix = Buffer.concat([
    Buffer.from("CLEA-SQLITE-SEMANTIC-FINGERPRINT", "ascii"),
    Buffer.from([0]), Buffer.from("v1", "ascii"), Buffer.from([0]),
    u64(canonicalBytes.length),
  ]);
  return createHash("sha256").update(Buffer.concat([prefix, canonicalBytes])).digest("hex");
}

test("legacy Python/Node envelope codec cross-check (not an independent database oracle)", () => {
  const python = process.env.PYTHON || "python";
  const helper = path.join(repoRoot, "scripts", "migrations", "export_c1_fingerprint_oracle_vector.py");
  const run = spawnSync(python, [helper], {
    cwd: repoRoot,
    encoding: "utf8",
    env: process.env,
    timeout: 30000,
  });
  assert.equal(run.status, 0, `Python fixture export failed: ${run.stderr || run.error || run.stdout}`);
  const vector = JSON.parse(run.stdout);
  const canonicalFromNode = Buffer.from(canonicalize(vector.envelope), "utf8");
  const canonicalFromPython = Buffer.from(vector.canonical_envelope_hex, "hex");
  assert.deepEqual(canonicalFromNode, canonicalFromPython,
    "Node RFC 8785 output must match Python canonical envelope bytes");
  assert.equal(semanticFingerprint(canonicalFromNode), vector.fingerprint_sha256,
    "Node SHA-256 framing must match the Python semantic fingerprint");
  assert.equal(vector.envelope.scope, "ORDINAL_1_PRE");
  assert.equal(vector.envelope.ordinal_decimal, "1");
  assert.equal(Object.keys(vector.envelope).length, 15);
});
