// Persist ChatGPT-generated PowerShell attachments before creating review-only task candidates.
// This module only downloads files. It never invokes PowerShell or any executor.
(() => {
  const STORAGE_KEY = "clea.ps1AttachmentAcquisitions";
  const DOWNLOAD_TIMEOUT_MS = 120000;

  function safeBaseName(value) {
    const raw = String(value || "script.ps1").replace(/\\/g, "/").split("/").pop();
    let name = raw.replace(/[<>:"/\\|?*\x00-\x1F]/g, "_").replace(/[. ]+$/g, "").trim();
    if (!name) name = "script.ps1";
    if (!/\.ps1$/i.test(name)) return null;
    return name.slice(0, 180);
  }

  function token(value) {
    return String(value || "").replace(/[^A-Za-z0-9._-]/g, "-").slice(0, 80) || "response";
  }

  function fingerprint(value) {
    let hash = 2166136261;
    const text = String(value || "");
    for (let i = 0; i < text.length; i++) {
      hash ^= text.charCodeAt(i);
      hash = Math.imul(hash, 16777619);
    }
    return (hash >>> 0).toString(16).padStart(8, "0");
  }

  function allowedUrl(value) {
    if (typeof value !== "string" || !value.trim()) return false;
    try {
      const url = new URL(value);
      return ["https:", "http:", "blob:"].includes(url.protocol);
    } catch {
      return false;
    }
  }

  async function inspectDownload(downloadId) {
    const items = await browser.downloads.search({ id: downloadId });
    const item = Array.isArray(items) ? items[0] : null;
    if (!item) return { pending: true };
    if (item.state === "interrupted") {
      return { failed: true, code: item.error || "DOWNLOAD_INTERRUPTED" };
    }
    if (item.state !== "complete") return { pending: true };
    if (item.exists === false || typeof item.filename !== "string" || !item.filename.trim()) {
      return { failed: true, code: "DOWNLOADED_FILE_NOT_PRESENT" };
    }
    if (item.fileSize === 0) {
      return { failed: true, code: "DOWNLOADED_FILE_EMPTY" };
    }
    if (!/\.ps1$/i.test(item.filename)) {
      return { failed: true, code: "DOWNLOADED_FILE_EXTENSION_MISMATCH" };
    }
    return {
      complete: true,
      local_path: item.filename,
      file_size: Number.isFinite(item.fileSize) ? item.fileSize : null,
      url: item.url || null
    };
  }

  function waitForDownload(downloadId) {
    return new Promise((resolve, reject) => {
      let settled = false;
      const cleanup = () => {
        clearTimeout(timer);
        try { browser.downloads.onChanged.removeListener(onChanged); } catch {}
      };
      const finish = (value, error) => {
        if (settled) return;
        settled = true;
        cleanup();
        if (error) reject(error);
        else resolve(value);
      };
      const check = async () => {
        try {
          const result = await inspectDownload(downloadId);
          if (result.complete) finish(result);
          else if (result.failed) finish(null, new Error(result.code));
        } catch (error) {
          finish(null, error);
        }
      };
      const onChanged = delta => {
        if (delta?.id === downloadId) void check();
      };
      const timer = setTimeout(() => finish(null, new Error("DOWNLOAD_COMPLETION_TIMEOUT")), DOWNLOAD_TIMEOUT_MS);
      browser.downloads.onChanged.addListener(onChanged);
      // The download may complete before the listener is registered; query immediately.
      void check();
    });
  }

  function makeCandidate(record, attachment, attachmentIndex, saved) {
    const responseToken = token(record.response_id);
    const attachmentIdentity = attachment.attachment_id || attachment.name || "attachment";
    const taskId = "clea-ps-file-" + responseToken + "-a" + attachmentIndex + "-" + fingerprint(attachmentIdentity + "|" + attachmentIndex);
    const title = "PowerShell 文件：" + attachment.name;
    const sourceFile = {
      name: attachment.name,
      attachment_id: attachment.attachment_id || null,
      download_id: saved.download_id,
      local_path: saved.local_path,
      file_size: saved.file_size,
      saved_at: saved.saved_at,
      acquisition_status: "saved"
    };
    return {
      status: "pending_confirmation",
      task_id: taskId,
      title,
      source_kind: "powershell_file_attachment",
      language: "powershell",
      block_index: null,
      raw: saved.local_path,
      source_file: sourceFile,
      task: {
        task_type: "command",
        title,
        executor: "powershell",
        action: "run_script_file",
        parameters: { script_path: saved.local_path },
        confirmation: "required",
        result_mode: "draft",
        metadata: {
          source_kind: "powershell_file_attachment",
          response_id: record.response_id,
          original_filename: attachment.name,
          attachment_id: attachment.attachment_id || null,
          download_id: saved.download_id,
          local_path: saved.local_path,
          file_size: saved.file_size,
          saved_at: saved.saved_at
        }
      }
    };
  }

  async function acquire(record) {
    if (!record || record.role !== "assistant") {
      return { candidates: [], results: [], code: "ROLE_NOT_ASSISTANT" };
    }
    if (record.status !== "observed") {
      return { candidates: [], results: [], code: "MESSAGE_NOT_OBSERVED" };
    }
    if (typeof record.response_id !== "string" || !record.response_id.trim()) {
      return { candidates: [], results: [], code: "RESPONSE_ID_MISSING" };
    }
    const files = (Array.isArray(record.content) ? record.content : [])
      .map((item, index) => ({ item, index }))
      .filter(({ item }) => item?.type === "file" && /\.ps1$/i.test(String(item.name || "")));

    if (!files.length) return { candidates: [], results: [], code: "NO_PS1_ATTACHMENTS" };
    if (!browser.downloads?.download || !browser.downloads?.search ||
        !browser.downloads?.onChanged?.addListener) {
      return {
        candidates: [],
        results: files.map(({ item }) => ({
          name: item.name || null, status: "failed", code: "DOWNLOADS_API_UNAVAILABLE"
        })),
        code: "DOWNLOADS_API_UNAVAILABLE"
      };
    }

    const stored = await browser.storage.local.get([STORAGE_KEY]);
    const acquisitions = Array.isArray(stored[STORAGE_KEY]) ? stored[STORAGE_KEY] : [];
    const candidates = [];
    const results = [];

    for (const { item, index } of files) {
      const name = safeBaseName(item.name);
      const url = item.url;
      const identity = [record.response_id, item.attachment_id || "", item.name || "", url || "", index].join("|");
      const acquisitionKey = fingerprint(identity);
      if (!name) {
        results.push({ name: item.name || null, status: "ignored", code: "NOT_A_PS1_FILENAME" });
        continue;
      }
      if (!allowedUrl(url)) {
        results.push({ name, status: "failed", code: "ATTACHMENT_URL_UNAVAILABLE" });
        continue;
      }

      const prior = acquisitions.find(entry => entry.acquisition_key === acquisitionKey && entry.status === "saved");
      if (prior?.download_id) {
        try {
          const previous = await inspectDownload(prior.download_id);
          if (previous.complete) {
            const saved = { ...prior, local_path: previous.local_path, file_size: previous.file_size };
            candidates.push(makeCandidate(record, { ...item, name }, index, saved));
            results.push({ name, status: "saved", reused: true, local_path: previous.local_path, download_id: prior.download_id });
            continue;
          }
        } catch {}
      }

      try {
        const requestedFilename = "CLEA/scripts/" + token(record.response_id) + "-" + name;
        const downloadId = await browser.downloads.download({
          url,
          filename: requestedFilename,
          conflictAction: "uniquify",
          saveAs: false
        });
        const completed = await waitForDownload(downloadId);
        const savedAt = new Date().toISOString();
        const saved = {
          acquisition_key: acquisitionKey,
          response_id: record.response_id,
          attachment_id: item.attachment_id || null,
          name,
          download_id: downloadId,
          local_path: completed.local_path,
          file_size: completed.file_size,
          saved_at: savedAt,
          status: "saved"
        };
        const oldIndex = acquisitions.findIndex(entry => entry.acquisition_key === acquisitionKey);
        if (oldIndex >= 0) acquisitions[oldIndex] = saved;
        else acquisitions.push(saved);
        candidates.push(makeCandidate(record, { ...item, name }, index, saved));
        results.push({ name, status: "saved", reused: false, local_path: completed.local_path, download_id: downloadId });
      } catch (error) {
        results.push({
          name,
          status: "failed",
          code: error?.message || "ATTACHMENT_DOWNLOAD_FAILED"
        });
      }
    }

    await browser.storage.local.set({ [STORAGE_KEY]: acquisitions.slice(-500) });
    return {
      candidates,
      results,
      code: candidates.length ? "PS1_ATTACHMENTS_SAVED" : "NO_PS1_ATTACHMENT_SAVED"
    };
  }

  globalThis.CLEA_ACQUIRE_PS1_ATTACHMENT_CANDIDATES = acquire;
})();
