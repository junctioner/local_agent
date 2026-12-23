const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

function read(file) {
  return fs.readFileSync(path.join(__dirname, "..", file), "utf8");
}

test("generation diagnostic snapshots use a dedicated content-to-background message", () => {
  const contract = read("extension/message-contract.js");
  const content = read("content/content.js");
  const background = read("extension/background.js");
  assert.match(contract, /GENERATION_DIAGNOSTICS_UPSERT/);
  assert.match(content, /scheduleDiagnosticFlush/);
  assert.match(content, /diagnosticStore\.snapshot\(\)/);
  assert.match(background, /isChatGPTContentSender\(sender\)/);
  assert.match(background, /MAX_DIAGNOSTIC_SNAPSHOT_BYTES/);
  assert.match(background, /MAX_DIAGNOSTIC_TABS/);
  assert.match(background, /DIAGNOSTIC_SNAPSHOT_INVALID/);
});

test("diagnostic query is extension-page-only and does not touch task or execution flows", () => {
  const background = read("extension/background.js");
  const queryAt = background.indexOf("GENERATION_DIAGNOSTICS_QUERY");
  const extensionGuardAt = background.indexOf("if (!isExtensionPageSender(sender))");
  assert.ok(queryAt > extensionGuardAt);
  assert.match(background, /GENERATION_DIAGNOSTICS_KEY/);
  assert.doesNotMatch(background.slice(queryAt, queryAt + 1200), /NATIVE_TASK_SUBMIT|CLEA_NATIVE_MESSAGING|POLICY/);
});

test("sidebar renders bounded diagnostic metadata without response body content", () => {
  const html = read("sidebar/sidebar.html");
  const sidebar = read("sidebar/sidebar.js");
  assert.match(html, /generation-diagnostics-events/);
  assert.match(sidebar, /renderGenerationDiagnostics/);
  assert.match(sidebar, /events\.slice\(-80\)/);
  assert.match(sidebar, /event\.event_kind/);
  assert.doesNotMatch(sidebar, /event\.content|response_text/);
});

const vm = require("node:vm");

function backgroundHarness(initial = {}, failFirstSet = false) {
  const data = { ...initial };
  let listener;
  let failSet = failFirstSet;
  const browser = {
    runtime: {
      id: "clea-test-extension",
      getURL: value => "moz-extension://clea-test-extension/" + value,
      onMessage: { addListener(fn) { listener = fn; } }
    },
    storage: { local: {
      async get(key) {
        if (typeof key === "string") return { [key]: data[key] };
        if (Array.isArray(key)) return Object.fromEntries(key.map(item => [item, data[item]]));
        return { ...data };
      },
      async set(value) {
        if (failSet) { failSet = false; throw new Error("simulated storage failure"); }
        Object.assign(data, value);
      }
    } },
    tabs: { query: async () => [], sendMessage: async () => ({ ok: false }) }
  };
  const sandbox = { browser, URL, TextEncoder, Date, console: { error() {}, debug() {} }, setTimeout, clearTimeout };
  sandbox.globalThis = sandbox;
  vm.runInNewContext(read("extension/message-contract.js"), sandbox);
  vm.runInNewContext(read("extension/background.js"), sandbox);
  return {
    data,
    contract: sandbox.CLEA_MESSAGE_CONTRACT,
    send: (message, sender) => listener(message, sender)
  };
}

function diagnosticSnapshot(id, patch = {}) {
  return { diagnostic_version: 2, session_id: id, events: [],
    response_activity_timeline: [], page_state_correlations: [], ...patch };
}
function chatGPTSender(tabId, url = "https://chatgpt.com/c/test") {
  return { id: "clea-test-extension", url, tab: { id: tabId, url } };
}
function sidebarSender() {
  return { id: "clea-test-extension", url: "moz-extension://clea-test-extension/sidebar/sidebar.html" };
}

test("background rejects diagnostic upserts from untrusted and non-ChatGPT senders", async () => {
  const h = backgroundHarness();
  const req = h.contract.request(h.contract.TYPES.GENERATION_DIAGNOSTICS_UPSERT,
    { snapshot: diagnosticSnapshot("untrusted") });
  const foreign = await h.send(req, { ...chatGPTSender(1), id: "foreign-extension" });
  const otherSite = await h.send(req, chatGPTSender(2, "https://example.com/"));
  assert.equal(foreign.error.code, "UNTRUSTED_DIAGNOSTIC_SOURCE");
  assert.equal(otherSite.error.code, "UNTRUSTED_DIAGNOSTIC_SOURCE");
  assert.equal(h.data["clea.generationDiagnostics"], undefined);
});

test("background stores valid snapshots and replaces the same tab's prior session", async () => {
  const h = backgroundHarness();
  for (const id of ["session-a", "session-b"]) {
    const req = h.contract.request(h.contract.TYPES.GENERATION_DIAGNOSTICS_UPSERT,
      { snapshot: diagnosticSnapshot(id) });
    assert.equal((await h.send(req, chatGPTSender(17))).ok, true);
  }
  const entries = h.data["clea.generationDiagnostics"];
  assert.equal(entries.length, 1);
  assert.equal(entries[0].tab_id, 17);
  assert.equal(entries[0].origin, "https://chatgpt.com");
  assert.equal(entries[0].session_id, "session-b");
});

test("background rejects malformed, over-count, and over-96-KiB snapshots", async () => {
  const h = backgroundHarness();
  const send = value => h.send(h.contract.request(h.contract.TYPES.GENERATION_DIAGNOSTICS_UPSERT,
    { snapshot: value }), chatGPTSender(9));
  assert.equal((await send(diagnosticSnapshot("bad", { events: "bad" }))).error.code,
    "DIAGNOSTIC_SNAPSHOT_INVALID");
  assert.equal((await send(diagnosticSnapshot("many", { events: Array(201).fill({}) }))).error.code,
    "DIAGNOSTIC_SNAPSHOT_INVALID");
  assert.equal((await send(diagnosticSnapshot("large", { events: [{ payload: "x".repeat(100 * 1024) }] }))).error.code,
    "DIAGNOSTIC_SNAPSHOT_TOO_LARGE");
  assert.equal(h.data["clea.generationDiagnostics"], undefined);
});

test("background retains only the newest twelve tab snapshots", async () => {
  const h = backgroundHarness();
  for (let tab = 1; tab <= 13; tab++) {
    const req = h.contract.request(h.contract.TYPES.GENERATION_DIAGNOSTICS_UPSERT,
      { snapshot: diagnosticSnapshot("s-" + tab) });
    assert.equal((await h.send(req, chatGPTSender(tab))).ok, true);
  }
  assert.deepEqual(Array.from(h.data["clea.generationDiagnostics"], x => x.tab_id),
    Array.from({ length: 12 }, (_, i) => i + 2));
});

test("diagnostic query is restricted to extension pages", async () => {
  const h = backgroundHarness({ "clea.generationDiagnostics": [
    { tab_id: 4, session_id: "saved", snapshot: diagnosticSnapshot("saved") }
  ] });
  const req = h.contract.request(h.contract.TYPES.GENERATION_DIAGNOSTICS_QUERY);
  const denied = await h.send(req, chatGPTSender(4));
  assert.equal(denied.error.code, "UNTRUSTED_EXTENSION_MESSAGE");
  const allowed = await h.send(req, sidebarSender());
  assert.equal(allowed.ok, true);
  assert.equal(allowed.data.entries[0].session_id, "saved");
});

test("diagnostic storage failure is returned and does not poison the write queue", async () => {
  const h = backgroundHarness({}, true);
  const make = id => h.contract.request(h.contract.TYPES.GENERATION_DIAGNOSTICS_UPSERT,
    { snapshot: diagnosticSnapshot(id) });
  const failed = await h.send(make("first"), chatGPTSender(1));
  const succeeded = await h.send(make("second"), chatGPTSender(2));
  assert.equal(failed.error.code, "DIAGNOSTIC_STORE_FAILED");
  assert.equal(succeeded.ok, true);
  assert.deepEqual(Array.from(h.data["clea.generationDiagnostics"], x => x.session_id), ["second"]);
});
