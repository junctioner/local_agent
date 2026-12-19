const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const root = path.join(__dirname, "..");
const scripts = [
  "extension/message-contract.js",
  "extension/content-type-router.js",
  "extension/language-code-analyzers.js",
  "extension/content-handler-registry.js",
  "extension/background.js"
];

function createPipeline(initialRecords = []) {
  const storage = { "clea.responses": structuredClone(initialRecords) };
  let messageListener = null;
  const sandbox = {
    console: { info() {}, error() {} },
    URL,
    Set,
    Map,
    Array,
    Object,
    String,
    Number,
    Math,
    JSON,
    Date,
    Promise,
    browser: {
      runtime: {
        id: "clea-test-extension",
        getURL: value => "moz-extension://clea-test/" + value,
        getManifest: () => ({ version: "0.1.0" }),
        onMessage: {
          addListener(listener) { messageListener = listener; }
        }
      },
      storage: {
        local: {
          async get(key) {
            return { [key]: structuredClone(storage[key] || []) };
          },
          async set(values) {
            for (const [key, value] of Object.entries(values)) {
              storage[key] = structuredClone(value);
            }
          }
        }
      },
      tabs: {
        async query() { return []; },
        async sendMessage() { return { ok: false }; }
      }
    }
  };
  sandbox.globalThis = sandbox;
  vm.createContext(sandbox);
  for (const file of scripts) {
    vm.runInContext(fs.readFileSync(path.join(root, file), "utf8"), sandbox, {
      filename: file
    });
  }
  assert.equal(typeof messageListener, "function");
  return {
    storage,
    send(record, sender = {
      id: "clea-test-extension",
      tab: { id: 42 },
      url: "https://chatgpt.com/c/test-conversation"
    }) {
      const request = sandbox.CLEA_MESSAGE_CONTRACT.request(
        sandbox.CLEA_MESSAGE_CONTRACT.TYPES.RESPONSE_UPSERT,
        { record }
      );
      return messageListener(request, sender);
    }
  };
}

test("basic response pipeline classifies, dispatches, and persists a captured response", async () => {
  const pipeline = createPipeline();
  const record = {
    response_id: "assistant:basic-flow-001",
    role: "assistant",
    status: "observed",
    captured_at: "2026-12-20T10:00:00.000Z",
    content: [
      { type: "text", text: "这是一个普通说明。" },
      { type: "code", language: "python", text: "print('hello')" },
      { type: "text", text: '{"ready":true}' }
    ]
  };

  const receipt = await pipeline.send(record);
  assert.equal(receipt.ok, true);
  assert.equal(receipt.data.stored, true);
  assert.equal(receipt.data.response_id, record.response_id);

  const stored = pipeline.storage["clea.responses"];
  assert.equal(stored.length, 1);
  assert.equal(stored[0].response_id, record.response_id);
  assert.deepEqual(
    Array.from(stored[0].content_analysis.formats),
    ["plain_text", "code", "json"]
  );
  assert.deepEqual(
    Array.from(stored[0].content_handler_results.results, item => item.handler),
    ["plain_text", "code", "json"]
  );
  assert.equal(stored[0].content_handler_results.results[1].result.execution_performed, false);
  assert.equal(stored[0].content_handler_results.results[2].result.valid, true);
  assert.equal(Object.hasOwn(stored[0], "task"), false);
});

test("a repeated response_id updates the existing record instead of duplicating it", async () => {
  const pipeline = createPipeline();
  const first = {
    response_id: "assistant:basic-flow-002",
    role: "assistant",
    captured_at: "2026-12-20T10:00:00.000Z",
    content: [{ type: "text", text: "第一版" }]
  };
  const second = {
    ...first,
    content: [{ type: "text", text: "更新后的完整内容" }]
  };

  assert.equal((await pipeline.send(first)).ok, true);
  assert.equal((await pipeline.send(second)).ok, true);
  assert.equal(pipeline.storage["clea.responses"].length, 1);
  assert.equal(pipeline.storage["clea.responses"][0].content[0].text, "更新后的完整内容");
});

test("response upsert rejects a sender outside the supported ChatGPT page", async () => {
  const pipeline = createPipeline();
  const receipt = await pipeline.send({
    response_id: "assistant:untrusted-001",
    role: "assistant",
    content: [{ type: "text", text: "should not persist" }]
  }, {
    id: "clea-test-extension",
    tab: { id: 42 },
    url: "https://example.com/"
  });

  assert.equal(receipt.ok, false);
  assert.equal(receipt.error.code, "UNTRUSTED_RESPONSE_SOURCE");
  assert.equal(pipeline.storage["clea.responses"].length, 0);
});
