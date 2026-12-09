import test from "node:test";
import assert from "node:assert/strict";
import { createBuildInfo } from "../scripts/build-extension.mjs";

test("build metadata records exact version, branch, commit and timestamp", () => {
  const info = createBuildInfo({
    version: "0.1.0",
    branch: "feature/example",
    commit: "123456789abc",
    builtAt: "2026-12-09T12:00:00.000Z"
  });
  assert.deepEqual(info, {
    version: "0.1.0",
    branch: "feature/example",
    commit: "123456789abc",
    builtAt: "2026-12-09T12:00:00.000Z"
  });
});