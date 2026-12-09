const STORAGE_KEY = "clea.responses";
const TASK_STORAGE_KEY = "clea.protocolTasks";
const MAX_RECORDS = 500;
const MAX_PROTOCOL_TASKS = 200;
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
    records.sort((a, b) => a.captured_at.localeCompare(b.captured_at));
    await browser.storage.local.set({ [STORAGE_KEY]: records.slice(-MAX_RECORDS) });

    // Protocol parsing is deliberately isolated from execution. A validated task is only a candidate.
    const candidates = globalThis.CLEA_PROTOCOL_PARSE_RESPONSE?.(record) || [];
    {
      const taskStore = await browser.storage.local.get(TASK_STORAGE_KEY);
      const previousTasks = Array.isArray(taskStore[TASK_STORAGE_KEY]) ? taskStore[TASK_STORAGE_KEY] : [];
      const tasks = previousTasks.filter(item => item.response_id !== record.response_id);
      for (let index = 0; index < candidates.length; index++) {
        const candidate = candidates[index];
        const taskKey = candidate.task_id || (record.response_id + ":block:" + index);
        const taskRecord = {
          task_key: taskKey,
          response_id: record.response_id,
          conversation_id: record.conversation_id || null,
          role: record.role,
          title: candidate.title || "未命名任务",
          task_id: candidate.task_id || null,
          status: candidate.status,
          error: candidate.error || null,
          task: candidate.task || null,
          raw: candidate.raw || "",
          detected_at: record.captured_at
        };
        const existing = tasks.findIndex(item => item.task_key === taskKey && item.response_id === record.response_id);
        if (existing >= 0) tasks[existing] = taskRecord;
        else tasks.push(taskRecord);
      }
      tasks.sort((a, b) => String(a.detected_at).localeCompare(String(b.detected_at)));
      await browser.storage.local.set({ [TASK_STORAGE_KEY]: tasks.slice(-MAX_PROTOCOL_TASKS) });
    }
  }).catch((error) => console.error("CLEA response/protocol storage failed", error));
  return false;
});

