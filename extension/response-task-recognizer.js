// 从已观察的 ChatGPT 响应中识别 PowerShell 代码块；只生成待审核候选，不执行命令。
(() => {
  const MAX_SCRIPT_LENGTH = 64 * 1024;
  const DEFAULT_WORKING_DIRECTORY = "D:\\workspace.git\\local_agent";

  function fingerprint(value) {
    let hash = 2166136261;
    const text = String(value || "");
    for (let i = 0; i < text.length; i++) {
      hash ^= text.charCodeAt(i);
      hash = Math.imul(hash, 16777619);
    }
    return (hash >>> 0).toString(16).padStart(8, "0");
  }

  function makeTaskGroupId(responseId) {
    const source = responseId.replace(/[^A-Za-z0-9._-]/g, "-").slice(0, 72);
    return "clea-ps-group-" + source + "-" + fingerprint(responseId);
  }

  function makeCodeBlockId(taskId) {
    return "clea-ps-block-" + fingerprint(taskId);
  }

  function makeTaskId(responseId, blockIndex, script) {
    const source = responseId.replace(/[^A-Za-z0-9._-]/g, "-").slice(0, 88);
    return "clea-ps-" + source + "-code-b" + blockIndex + "-" + fingerprint(script);
  }

  function titleFromScript(script, blockIndex) {
    const firstLine = script.split(/\r?\n/).map(line => line.trim()).find(Boolean) || "";
    return (firstLine || "PowerShell 代码块 " + (blockIndex + 1)).slice(0, 100);
  }

  function extract(record, options = {}) {
    const workingDirectory = typeof options.working_directory === "string" && options.working_directory.trim()
      ? options.working_directory.trim() : "D:\\workspace.git\\local_agent";
    if (!record || record.role !== "assistant") {
      return { candidates: [], code: "ROLE_NOT_ASSISTANT" };
    }
    if (record.status !== "observed") {
      return { candidates: [], code: "MESSAGE_NOT_OBSERVED" };
    }
    if (typeof record.response_id !== "string" || !record.response_id.trim()) {
      return { candidates: [], code: "RESPONSE_ID_MISSING" };
    }
    if (!Array.isArray(record.content)) {
      return { candidates: [], code: "CONTENT_INVALID" };
    }

    const candidates = [];
    const taskGroupId = makeTaskGroupId(record.response_id);
    let blockIndex = 0;
    for (const item of record.content) {
      if (!item || item.type !== "code" ||
          !["powershell", "pwsh", "ps1"].includes(String(item.language || "").toLowerCase()) ||
          typeof item.text !== "string") continue;

      // Preserve the captured code block byte-for-byte at the JavaScript string level.
      // Use trim only to reject whitespace-only blocks; do not silently rewrite user-visible script.
      const script = item.text;
      const currentIndex = blockIndex++;
      if (!script.trim() || script.length > MAX_SCRIPT_LENGTH) continue;

      const taskId = makeTaskId(record.response_id, currentIndex, script);
      const title = titleFromScript(script, currentIndex);
      const codeBlockId = makeCodeBlockId(taskId);
      candidates.push({
        status: "pending_confirmation",
        task_id: taskId,
        task_group_id: taskGroupId,
        code_block_id: codeBlockId,
        block_sequence: currentIndex,
        title,
        source_kind: "powershell_code_block",
        language: String(item.language).toLowerCase(),
        block_index: currentIndex,
        raw: script,
        task: {
          task_type: "command",
          title,
          executor: "powershell",
          action: "run_script",
          parameters: { script, working_directory: workingDirectory },
          confirmation: "required",
          result_mode: "draft",
          metadata: {
            source_kind: "powershell_code_block",
            response_id: record.response_id,
            block_index: currentIndex,
            task_group_id: taskGroupId,
            code_block_id: codeBlockId,
            block_sequence: currentIndex
          }
        }
      });
    }

    return {
      candidates,
      code: candidates.length ? "POWERSHELL_CODE_BLOCK_FOUND" : "POWERSHELL_CODE_BLOCK_NOT_FOUND"
    };
  }

  globalThis.CLEA_EXTRACT_POWERSHELL_CANDIDATES = extract;
})();
