import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";

const root = path.resolve(import.meta.dirname, "..");

test("Host session lifecycle snapshot is persisted and rendered in the sidebar", () => {
  const background = fs.readFileSync(path.join(root, "extension/background.js"), "utf8");
  const sidebar = fs.readFileSync(path.join(root, "sidebar/sidebar.js"), "utf8");
  const markup = fs.readFileSync(path.join(root, "sidebar/sidebar.html"), "utf8");
  assert.match(background, /onHostSessionChanged\(event =>/);
  assert.match(background, /clea\.hostSessionState/);
  assert.match(background, /getHostSessionState\(\)/);
  assert.match(sidebar, /function renderHostSessionState\(state\)/);
  assert.match(sidebar, /changes\[HOST_SESSION_STORAGE_KEY\]/);
  assert.match(sidebar, /powershell_context_preserved/);
  assert.match(markup, /id="powershell-host-status"/);
});
