const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { test } = require("node:test");

test("Node JCS implementation matches shared RFC 8785 vectors", async () => {
  const canonicalize = (await import("canonicalize")).default;
  const fixturePath = path.join(__dirname, "fixtures", "jcs-vectors.json");
  const vectors = JSON.parse(fs.readFileSync(fixturePath, "utf8")).vectors;

  assert.ok(vectors.length >= 6);
  for (const vector of vectors) {
    assert.equal(canonicalize(vector.input), vector.canonical, vector.name);
  }
  // Use an actual lone UTF-16 surrogate, not a literal backslash-u sequence.
  assert.throws(() => canonicalize({ value: String.fromCharCode(0xD800) }));
});
