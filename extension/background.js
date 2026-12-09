const STORAGE_KEY = "clea.responses";
const TASK_STORAGE_KEY = "clea.protocolTasks";
const TASK_CONFLICT_KEY = "clea.protocolTaskConflicts";
const MAX_RECORDS = 500;
let writeQueue = Promise.resolve();

browser.runtime.onMessage.addListener((message) => {
  if (!message || message.type !== "CLEA_RESPONSE_UPSERT" || !message.record) return false;
  const record = message.record;
  if (!record.response_id || !["user", "assistant", "system", "unknown"].includes(record.role)) return false;

  writeQueue = writeQueue.then(async () => {
    const stored = await browser.storage.local.get(STORAGE_KEY);
    const records = Array.isArray(stored[STORAGE_KEY]) ? stored[STORAGE_KEY] : [];
    const index = records.findIndex((item) => item.response_id === record.response_id);
    if (index >= 0) records[index] = { ...records[index], ...record };
    else records.push(record);
    records.sort((a, b) => String(a.captured_at || "").localeCompare(String(b.captured_at || "")));
    await browser.storage.local.set({ [STORAGE_KEY]: records.slice(-MAX_RECORDS) });

    // Parsing and task bookkeeping remain capture-only: no Native Host or executor calls.
    const candidates = globalThis.CLEA_PROTOCOL_PARSE_RESPONSE?.(record) || [];
    const taskStore = await browser.storage.local.get([TASK_STORAGE_KEY, TASK_CONFLICT_KEY]);
    const result = globalThis.CLEA_TASK_UPSERT_CANDIDATES?.(
      taskStore[TASK_STORAGE_KEY] || [],
      taskStore[TASK_CONFLICT_KEY] || [],
      candidates,
      record
    );
    if (result) {
      // Policy evaluation is a local bookkeeping step only; no executor or Native Host is invoked.
      if (typeof globalThis.CLEA_POLICY_APPLY_TO_TASKS !== "function") {
        throw new Error("CLEA policy task bridge unavailable; refusing to persist unreviewed validated tasks");
      }
      const policyTasks = globalThis.CLEA_POLICY_APPLY_TO_TASKS(result.tasks);
      await browser.storage.local.set({
        [TASK_STORAGE_KEY]: policyTasks,
        [TASK_CONFLICT_KEY]: result.conflicts
      });
    }
  }).catch((error) => console.error("CLEA response/task storage failed", error));
  return false;
});
