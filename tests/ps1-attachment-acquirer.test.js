const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(
  path.join(__dirname, "../extension/ps1-attachment-acquirer.js"),
  "utf8"
);

function createHarness(options = {}) {
  const storage = {};
  const listeners = new Set();
  const downloadCalls = [];
  let nextId = 41;
  const browser = {
    storage: {
      local: {
        async get(keys) {
          const result = {};
          for (const key of keys) result[key] = storage[key];
          return result;
        },
        async set(values) { Object.assign(storage, values); }
      }
    },
    downloads: {
      onChanged: {
        addListener(listener) { listeners.add(listener); },
        removeListener(listener) { listeners.delete(listener); }
      },
      async download(args) {
        downloadCalls.push(args);
        if (options.downloadError) throw new Error(options.downloadError);
        return nextId++;
      },
      async search({ id }) {
        if (options.searchError) throw new Error(options.searchError);
        if (options.interrupted) {
          return [{ id, state: "interrupted", error: "NETWORK_FAILED" }];
        }
        return [{
          id,
          state: "complete",
          exists: true,
          filename: "C:/Users/test/Downloads/CLEA/scripts/assistant-response-test-script.ps1",
          fileSize: 128,
          url: "https://files.oaiusercontent.com/test"
        }];
      }
    }
  };
  const sandbox = {
    browser,
    URL,
    setTimeout,
    clearTimeout,
    Date,
    Math,
    String,
    Number,
    Array,
    Object,
    RegExp,
    Error,
    Promise,
    globalThis: null
  };
  sandbox.globalThis = sandbox;
  vm.runInNewContext(source, sandbox, { filename: "ps1-attachment-acquirer.js" });
  return {
    acquire: sandbox.CLEA_ACQUIRE_PS1_ATTACHMENT_CANDIDATES,
    storage,
    downloadCalls,
    listeners
  };
}

function record(content, overrides = {}) {
  return {
    response_id: "assistant:response-test",
    role: "assistant",
    status: "observed",
    content,
    ...overrides
  };
}

test("a completed PS1 attachment is saved before a review-only task candidate is returned", async () => {
  const h = createHarness();
  const result = await h.acquire(record([{
    type: "file",
    name: "setup.ps1",
    url: "https://files.oaiusercontent.com/setup.ps1",
    attachment_id: "file-001"
  }]));

  assert.equal(h.downloadCalls.length, 1);
  assert.equal(h.downloadCalls[0].saveAs, false);
  assert.equal(h.downloadCalls[0].conflictAction, "uniquify");
  assert.match(h.downloadCalls[0].filename, /^CLEA\/scripts\//);
  assert.equal(result.candidates.length, 1);
  assert.equal(result.candidates[0].status, "pending_confirmation");
  assert.equal(result.candidates[0].source_kind, "powershell_file_attachment");
  assert.equal(result.candidates[0].task.action, "run_script_file");
  assert.match(result.candidates[0].task.parameters.script_path, /\.ps1$/i);
  assert.equal(result.candidates[0].source_file.download_id, 41);
  assert.equal(result.results[0].status, "saved");
});

test("a failed or interrupted download never creates a task candidate", async () => {
  for (const options of [{ downloadError: "PERMISSION_DENIED" }, { interrupted: true }]) {
    const h = createHarness(options);
    const result = await h.acquire(record([{
      type: "file",
      name: "setup.ps1",
      url: "https://files.oaiusercontent.com/setup.ps1"
    }]));
    assert.equal(result.candidates.length, 0);
    assert.equal(result.results[0].status, "failed");
  }
});

test("non-PS1 attachments are ignored and do not start downloads", async () => {
  const h = createHarness();
  const result = await h.acquire(record([{
    type: "file",
    name: "notes.txt",
    url: "https://files.oaiusercontent.com/notes.txt"
  }]));
  assert.equal(h.downloadCalls.length, 0);
  assert.equal(result.candidates.length, 0);
  assert.equal(result.code, "NO_PS1_ATTACHMENTS");
});

test("non-assistant and non-observed records do not start downloads", async () => {
  for (const overrides of [{ role: "user" }, { status: "streaming" }]) {
    const h = createHarness();
    const result = await h.acquire(record([{
      type: "file",
      name: "setup.ps1",
      url: "https://files.oaiusercontent.com/setup.ps1"
    }], overrides));
    assert.equal(h.downloadCalls.length, 0);
    assert.equal(result.candidates.length, 0);
  }
});

test("a previously completed acquisition is reused without downloading again", async () => {
  const h = createHarness();
  const attachment = {
    type: "file",
    name: "setup.ps1",
    url: "https://files.oaiusercontent.com/setup.ps1",
    attachment_id: "file-001"
  };
  const first = await h.acquire(record([attachment]));
  const second = await h.acquire(record([attachment]));
  assert.equal(first.candidates.length, 1);
  assert.equal(second.candidates.length, 1);
  assert.equal(h.downloadCalls.length, 1);
  assert.equal(second.results[0].reused, true);
});


test("multiple PS1 attachments in one response receive distinct stable task IDs", async () => {
  const h = createHarness();
  const attachments = [
    { type: "file", name: "first.ps1", url: "https://files.oaiusercontent.com/first.ps1", attachment_id: "file-001" },
    { type: "file", name: "second.ps1", url: "https://files.oaiusercontent.com/second.ps1", attachment_id: "file-002" }
  ];
  const first = await h.acquire(record(attachments));
  const repeated = await h.acquire(record(attachments));

  assert.equal(first.candidates.length, 2);
  assert.notEqual(first.candidates[0].task_id, first.candidates[1].task_id);
  assert.equal(first.candidates[0].task_id, repeated.candidates[0].task_id);
  assert.equal(first.candidates[1].task_id, repeated.candidates[1].task_id);
});


test("sandbox URLs are not passed to the Firefox downloads API or promoted to candidates", async () => {
  const h = createHarness();
  const result = await h.acquire(record([{
    type: "file",
    name: "sandbox-script.ps1",
    url: "sandbox:/mnt/data/sandbox-script.ps1",
    attachment_id: "sandbox-file-1"
  }]));
  assert.equal(h.downloadCalls.length, 0);
  assert.equal(result.candidates.length, 0);
  assert.equal(result.results[0].status, "failed");
  assert.equal(result.results[0].code, "ATTACHMENT_URL_UNAVAILABLE");
});
