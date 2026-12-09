const STORAGE_KEY = "clea.responses";
const DOWNLOAD_STORAGE_KEY = "clea.downloadEvents";
const TASK_STORAGE_KEY = "clea.protocolTasks";
const MAX_RECORDS = 500;
const MAX_DOWNLOAD_EVENTS = 200;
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
    if (candidates.length) {
      const taskStore = await browser.storage.local.get(TASK_STORAGE_KEY);
      const tasks = Array.isArray(taskStore[TASK_STORAGE_KEY]) ? taskStore[TASK_STORAGE_KEY] : [];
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

function safeSourceUrl(value) {
  if (!value) return null;
  try {
    const url = new URL(value);
    if (!["http:", "https:", "blob:"].includes(url.protocol)) return null;
    return url.origin + url.pathname;
  } catch {
    return null;
  }
}

function safeFileName(value) {
  if (!value) return null;
  return String(value).split(/[\\/]/).filter(Boolean).pop()?.slice(0, 260) || null;
}

function eventFromDownload(item) {
  return {
    event_id: "firefox-download:" + item.id,
    download_id: item.id,
    name: safeFileName(item.filename),
    source_url: safeSourceUrl(item.finalUrl || item.url),
    mime_type: item.mime || null,
    size_bytes: Number.isFinite(item.fileSize) && item.fileSize >= 0 ? item.fileSize : null,
    state: item.state || "unknown",
    error: item.error || null,
    start_time: item.startTime || null,
    end_time: item.endTime || null,
    captured_at: new Date().toISOString(),
    source_response_id: null,
    association_status: "unmatched"
  };
}

function persistDownloadEvent(event) {
  writeQueue = writeQueue.then(async () => {
    const stored = await browser.storage.local.get(DOWNLOAD_STORAGE_KEY);
    const events = Array.isArray(stored[DOWNLOAD_STORAGE_KEY]) ? stored[DOWNLOAD_STORAGE_KEY] : [];
    const index = events.findIndex((item) => item.download_id === event.download_id);
    if (index >= 0) events[index] = { ...events[index], ...event };
    else events.push(event);
    events.sort((a, b) => String(a.captured_at).localeCompare(String(b.captured_at)));
    await browser.storage.local.set({ [DOWNLOAD_STORAGE_KEY]: events.slice(-MAX_DOWNLOAD_EVENTS) });
  }).catch((error) => console.error("CLEA download event write failed", error));
}

if (browser.downloads?.onCreated && browser.downloads?.onChanged) {
  browser.downloads.onCreated.addListener((item) => persistDownloadEvent(eventFromDownload(item)));
  browser.downloads.onChanged.addListener((delta) => {
    const event = {
      event_id: "firefox-download:" + delta.id,
      download_id: delta.id,
      captured_at: new Date().toISOString(),
      source_response_id: null,
      association_status: "unmatched"
    };
    if (delta.state) event.state = delta.state.current;
    if (delta.error) event.error = delta.error.current;
    if (delta.filename) event.name = safeFileName(delta.filename.current);
    if (delta.fileSize) {
      const size = delta.fileSize.current;
      event.size_bytes = Number.isFinite(size) && size >= 0 ? size : null;
    }
    if (delta.endTime) event.end_time = delta.endTime.current || null;
    persistDownloadEvent(event);
  });
}
