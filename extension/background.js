const STORAGE_KEY = "clea.responses";
const MAX_RECORDS = 500;

browser.runtime.onMessage.addListener(async (message) => {
  if (!message || message.type !== "CLEA_RESPONSE_UPSERT" || !message.record) return;
  const record = message.record;
  if (!record.response_id || !["user", "assistant", "system", "unknown"].includes(record.role)) return;
  const stored = await browser.storage.local.get(STORAGE_KEY);
  const records = Array.isArray(stored[STORAGE_KEY]) ? stored[STORAGE_KEY] : [];
  const index = records.findIndex((item) => item.response_id === record.response_id);
  if (index >= 0) records[index] = { ...records[index], ...record };
  else records.push(record);
  records.sort((a, b) => a.captured_at.localeCompare(b.captured_at));
  await browser.storage.local.set({ [STORAGE_KEY]: records.slice(-MAX_RECORDS) });
});

browser.runtime.onMessage.addListener((message) => {
  if (message?.type === "CLEA_GET_STATUS") {
    return Promise.resolve({ captureOnly: true, nativeHostConnected: false });
  }
});
