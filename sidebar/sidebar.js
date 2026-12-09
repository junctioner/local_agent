const STORAGE_KEY = "clea.responses";
const recordsNode = document.getElementById("records");
const countNode = document.getElementById("count");

function previewOf(record) {
  const preferred = record.content.find((item) => item.type === "text") ||
    record.content.find((item) => item.type === "code") ||
    record.content.find((item) => item.type === "table");
  if (!preferred) return record.content.map((item) => item.type).join("、");
  if (preferred.type === "table") return preferred.rows.map((row) => row.join(" | ")).join("\n");
  return preferred.text || "";
}

function render(records) {
  countNode.textContent = String(records.length);
  recordsNode.replaceChildren();
  if (!records.length) {
    const empty = document.createElement("p");
    empty.className = "empty";
    empty.textContent = "等待 ChatGPT 页面响应……";
    recordsNode.append(empty);
    return;
  }
  [...records].reverse().forEach((record) => {
    const article = document.createElement("article");
    article.className = "record";
    const title = document.createElement("div");
    title.className = "record-title";
    title.textContent = (record.role || "unknown") + " · " + (record.status || "captured");
    const preview = document.createElement("div");
    preview.className = "preview";
    preview.textContent = previewOf(record).slice(0, 1200) || "（无可提取文本）";
    const meta = document.createElement("div");
    meta.className = "meta";
    meta.textContent = new Date(record.captured_at).toLocaleString() + " · " + record.content.length + " 个内容片段";
    article.append(title, preview, meta);
    recordsNode.append(article);
  });
}

async function load() {
  const stored = await browser.storage.local.get(STORAGE_KEY);
  render(Array.isArray(stored[STORAGE_KEY]) ? stored[STORAGE_KEY] : []);
}

browser.storage.onChanged.addListener((changes, area) => {
  if (area === "local" && changes[STORAGE_KEY]) render(changes[STORAGE_KEY].newValue || []);
});
load();
