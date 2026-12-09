const STORAGE_KEY = "clea.responses";
const recordsNode = document.getElementById("records");
const countNode = document.getElementById("count");

function textContentOf(record) {
  const textItem = record.content.find((item) => item.type === "text");
  return textItem?.text || "";
}

function previewOf(record) {
  const text = textContentOf(record);
  if (text) return text;
  const preferred = record.content.find((item) => item.type === "code") ||
    record.content.find((item) => item.type === "table");
  if (!preferred) return record.content.map((item) => item.type).join("、");
  if (preferred.type === "table") return preferred.rows.map((row) => row.join(" | ")).join("\n");
  return preferred.text || "";
}

function fullContentOf(record) {
  const sections = [];
  const text = textContentOf(record);
  if (text) sections.push(text);

  for (const item of record.content) {
    if (item.type === "code" && item.text) {
      sections.push(`\n\n${item.language ? "[" + item.language + "]" : "[代码]"}\n${item.text}`);
    } else if (item.type === "link" && item.url) {
      sections.push(`\n链接：${item.label || item.url}\n${item.url}`);
    } else if (item.type === "image") {
      sections.push(`\n[图片] ${item.alt || item.source || "未提供描述"}`);
    } else if (item.type === "file") {
      sections.push(`\n[附件] ${item.name || "未命名文件"}${item.url ? "\n" + item.url : ""}${item.mime_type ? "\nMIME： " + item.mime_type : ""}${item.size_bytes != null ? "\n大小： " + item.size_bytes + " bytes" : ""}${item.attachment_id ? "\n附件 ID： " + item.attachment_id : ""}\n采集状态： ${item.acquisition_status || "metadata_only"}`);
    } else if (item.type === "table" && Array.isArray(item.rows)) {
      sections.push("\n[表格]\n" + item.rows.map((row) => row.join(" | ")).join("\n"));
    }
  }
  return sections.join("");
}

async function copyText(value) {
  if (navigator.clipboard?.writeText) {
    await navigator.clipboard.writeText(value);
    return;
  }

  const textarea = document.createElement("textarea");
  textarea.value = value;
  textarea.style.position = "fixed";
  textarea.style.opacity = "0";
  document.body.append(textarea);
  textarea.select();
  const copied = document.execCommand("copy");
  textarea.remove();
  if (!copied) throw new Error("浏览器未能访问剪贴板");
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

    const body = fullContentOf(record);
    const preview = document.createElement("div");
    preview.className = "preview";
    preview.textContent = body || "（无可提取文本）";

    const actions = document.createElement("div");
    actions.className = "record-actions";

    const expandButton = document.createElement("button");
    expandButton.type = "button";
    expandButton.className = "action-button";
    expandButton.textContent = "展开全文";
    expandButton.addEventListener("click", () => {
      const expanded = preview.classList.toggle("expanded");
      expandButton.textContent = expanded ? "收起内容" : "展开全文";
    });

    const copyButton = document.createElement("button");
    copyButton.type = "button";
    copyButton.className = "action-button";
    copyButton.textContent = "复制完整内容";
    copyButton.addEventListener("click", async () => {
      try {
        await copyText(fullContentOf(record));
        copyButton.textContent = "已复制";
      } catch (error) {
        copyButton.textContent = "复制失败";
        console.error("CLEA clipboard copy failed", error);
      }
      window.setTimeout(() => {
        copyButton.textContent = "复制完整内容";
      }, 1800);
    });

    actions.append(expandButton, copyButton);

    const meta = document.createElement("div");
    meta.className = "meta";
    const charCount = [...body].length;
    meta.textContent = new Date(record.captured_at).toLocaleString() +
      " · " + record.content.length + " 个内容片段 · " + charCount + " 字";

    article.append(title, preview, actions, meta);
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
