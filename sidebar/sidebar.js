const STORAGE_KEY = "clea.responses";
const TASK_STORAGE_KEY = "clea.protocolTasks";
const TASK_CONFLICT_KEY = "clea.protocolTaskConflicts";
const PROTOCOL_DIAGNOSTIC_KEY = "clea.protocolDiagnostics";
const PROTOCOL_OBSERVATION_KEY = "clea.protocolObservations";
const recordsNode = document.getElementById("records");
const countNode = document.getElementById("count");
const tasksNode = document.getElementById("protocol-tasks");
const taskCountNode = document.getElementById("protocol-count");
const protocolLogsNode = document.getElementById("protocol-logs");
const protocolLogCountNode = document.getElementById("protocol-log-count");
const statusNode = document.getElementById("status");
const messageContract = globalThis.CLEA_MESSAGE_CONTRACT;
const nativeCheckButton = document.getElementById("native-check");
const nativeStatusNode = document.getElementById("native-status");
const exportBackupButton = document.getElementById("export-backup");
const backupStatusNode = document.getElementById("backup-status");
const extensionIdNode = document.getElementById("extension-id");
const buildInfo = globalThis.CLEA_BUILD_INFO || {};
const buildFields = {
  version: document.getElementById("build-version"),
  branch: document.getElementById("build-branch"),
  commit: document.getElementById("build-commit"),
  builtAt: document.getElementById("build-time")
};
if (buildFields.version) buildFields.version.textContent = buildInfo.version || "未知";
if (buildFields.branch) buildFields.branch.textContent = buildInfo.branch || "未注入构建信息";
if (buildFields.commit) buildFields.commit.textContent = buildInfo.commit || "未知";
if (buildFields.builtAt) buildFields.builtAt.textContent = buildInfo.builtAt || "未知";
const diagnosticsNode = document.getElementById("diagnostics-content");
const generationDiagnosticsSummary = document.getElementById("generation-diagnostics-summary");
const generationDiagnosticsEvents = document.getElementById("generation-diagnostics-events");
const copyGenerationDiagnosticButton = document.getElementById("copy-generation-diagnostic");
const generationDiagnosticCopyStatus = document.getElementById("generation-diagnostic-copy-status");
const TARGET_DIAGNOSTIC_TASK_ID = "clea-m244-smoke-20261209-01";
const diagnosticState = {
  loadStatus: "尚未读取",
  error: "",
  responseCount: 0,
  taskCount: 0,
  targetFound: false,
  targetStatus: "未检查",
  targetHostStatus: "未检查",
  renderedCards: 0,
  protocolLogs: [],
  generationDiagnosticEvents: null,
  generationDiagnostic: null
};
if (extensionIdNode) extensionIdNode.textContent = browser.runtime.id;


function refreshGenerationDiagnosticExport() {
  const builder = globalThis.CLEA_GENERATION_DIAGNOSTIC_EXPORT;
  diagnosticState.generationDiagnostic = builder?.build({
    eventSnapshot: diagnosticState.generationDiagnosticEvents,
    protocolLogs: diagnosticState.protocolLogs
  });
  if (copyGenerationDiagnosticButton) {
    copyGenerationDiagnosticButton.disabled = !diagnosticState.generationDiagnostic;
  }
  if (generationDiagnosticCopyStatus) {
    generationDiagnosticCopyStatus.textContent = diagnosticState.generationDiagnostic
      ? "诊断数据已就绪"
      : "尚无可导出的诊断数据";
  }
}

function renderGenerationDiagnostics(entries) {
  if (!generationDiagnosticsSummary || !generationDiagnosticsEvents) return;
  const validEntries = Array.isArray(entries) ? entries : [];
  const events = validEntries.flatMap(entry => (entry?.snapshot?.events || []).map(event => ({
    ...event, diagnostic_tab_id: entry.tab_id, diagnostic_origin: entry.origin
  }))).sort((a, b) => String(a.captured_at).localeCompare(String(b.captured_at)));
  const overflow = validEntries.reduce((sum, entry) =>
    sum + (Number(entry?.snapshot?.discarded_event_count) || 0), 0);
  diagnosticState.generationDiagnosticEvents = {
    diagnostic_version: validEntries[0]?.snapshot?.diagnostic_version ?? null,
    session_id: validEntries.map(entry => entry?.session_id || entry?.snapshot?.session_id).filter(Boolean).join(",") || null,
    event_count: events.length,
    discarded_event_count: overflow,
    overflow: overflow ? { event_kind: "diagnostic_overflow", discarded_event_count: overflow } : null,
    events
  };
  refreshGenerationDiagnosticExport();
  generationDiagnosticsSummary.textContent =
    validEntries.length + " 个页面会话 · " + events.length + " 条事件 · 丢弃 " + overflow + " 条";
  generationDiagnosticsEvents.replaceChildren();
  if (!events.length) {
    const empty = document.createElement("p");
    empty.className = "empty";
    empty.textContent = "尚无诊断事件；打开 ChatGPT 页面后会自动采集。";
    generationDiagnosticsEvents.append(empty);
    return;
  }
  events.slice(-80).reverse().forEach(event => {
    const item = document.createElement("article");
    item.className = "generation-diagnostic-event";
    const title = document.createElement("strong");
    title.textContent = event.event_kind || "unknown_event";
    const detail = document.createElement("span");
    const change = event.change || {};
    const state = change.current_state ? " · 状态 " + change.current_state : "";
    const response = event.response_id ? " · 响应 " + event.response_id : " · 页面级";
    detail.textContent = (event.captured_at || "时间未知") + response + state;
    const scope = document.createElement("span");
    scope.textContent = (event.scope?.relation || "scope_unknown") +
      " · " + (event.source || "source_unknown") +
      " · 标签页 " + String(event.diagnostic_tab_id);
    item.append(title, detail, scope);
    generationDiagnosticsEvents.append(item);
  });
}

async function loadGenerationDiagnostics() {
  if (!generationDiagnosticsSummary || !messageContract?.TYPES.GENERATION_DIAGNOSTICS_QUERY) return;
  try {
    const response = await browser.runtime.sendMessage(messageContract.request(
      messageContract.TYPES.GENERATION_DIAGNOSTICS_QUERY
    ));
    if (!response?.ok) throw new Error(response?.error?.message || "读取诊断数据失败");
    renderGenerationDiagnostics(response.data?.entries || []);
  } catch (error) {
    generationDiagnosticsSummary.textContent = "诊断数据读取失败 · " + (error?.message || String(error));
  }
}

function renderDiagnostics() {
  if (!diagnosticsNode) return;
  const rows = [
    ["页面地址", location.href],
    ["扩展 ID", browser.runtime.id],
    ["存储读取", diagnosticState.loadStatus],
    ["响应记录", String(diagnosticState.responseCount)],
    ["协议任务", String(diagnosticState.taskCount)],
    ["目标任务", diagnosticState.targetFound ? "存在" : "不存在"],
    ["目标任务状态", diagnosticState.targetStatus],
    ["Windows 回执", diagnosticState.targetHostStatus],
    ["已渲染任务卡片", String(diagnosticState.renderedCards)],
    ["最近错误", diagnosticState.error || "无"]
  ];
  diagnosticsNode.replaceChildren();
  for (const [label, value] of rows) {
    const row = document.createElement("div");
    row.className = "diagnostic-row";
    const name = document.createElement("span");
    name.className = "diagnostic-label";
    name.textContent = label;
    const result = document.createElement("span");
    result.className = "diagnostic-value";
    result.textContent = value;
    row.append(name, result);
    diagnosticsNode.append(row);
  }
}

async function checkInternalConnections() {
  if (!messageContract) {
    statusNode.textContent = "通信协议未加载";
    return;
  }
  try {
    const background = await browser.runtime.sendMessage(
      messageContract.request(messageContract.TYPES.BACKGROUND_PING)
    );
    if (!background?.ok) {
      statusNode.textContent = "后台通信失败 · " + (background?.error?.code || "UNKNOWN");
      return;
    }
    const page = await browser.runtime.sendMessage(
      messageContract.request(messageContract.TYPES.ACTIVE_TAB_PING)
    );
    statusNode.textContent = page?.ok
      ? "后台已连接 · ChatGPT 页面已连接"
      : "后台已连接 · 页面未连接：" + (page?.error?.code || "UNKNOWN");
  } catch (error) {
    statusNode.textContent = "扩展通信失败 · " + (error?.message || "未知错误");
    console.error("CLEA internal messaging check failed", error);
  }
}

async function exportLocalBackup() {
  if (!exportBackupButton || !backupStatusNode) return;
  const confirmed = window.confirm(
    "将导出此 CLEA 扩展保存的对话响应、协议任务和任务冲突记录。文件可能包含对话内容，请妥善保管。是否继续？"
  );
  if (!confirmed) return;

  exportBackupButton.disabled = true;
  backupStatusNode.textContent = "正在读取本地数据…";
  let objectUrl = null;
  try {
    // Explicit allowlist: do not export unrelated or future credential-like storage keys.
    const keys = [STORAGE_KEY, TASK_STORAGE_KEY, TASK_CONFLICT_KEY];
    const stored = await browser.storage.local.get(keys);
    const responses = Array.isArray(stored[STORAGE_KEY]) ? stored[STORAGE_KEY] : [];
    const tasks = Array.isArray(stored[TASK_STORAGE_KEY]) ? stored[TASK_STORAGE_KEY] : [];
    const conflicts = Array.isArray(stored[TASK_CONFLICT_KEY]) ? stored[TASK_CONFLICT_KEY] : [];
    const exportedAt = new Date().toISOString();
    const manifest = browser.runtime.getManifest();
    const backup = {
      format: "CLEA_LOCAL_BACKUP",
      format_version: 1,
      exported_at: exportedAt,
      source: {
        extension_id: browser.runtime.id,
        extension_version: manifest.version || "unknown"
      },
      counts: {
        responses: responses.length,
        protocol_tasks: tasks.length,
        task_conflicts: conflicts.length
      },
      data: {
        [STORAGE_KEY]: responses,
        [TASK_STORAGE_KEY]: tasks,
        [TASK_CONFLICT_KEY]: conflicts
      }
    };
    const blob = new Blob([JSON.stringify(backup, null, 2)], {
      type: "application/json;charset=utf-8"
    });
    objectUrl = URL.createObjectURL(blob);
    const link = document.createElement("a");
    const safeTimestamp = exportedAt.replace(/[:.]/g, "-");
    link.href = objectUrl;
    link.download = `clea-backup-${safeTimestamp}.json`;
    link.hidden = true;
    document.body.append(link);
    link.click();
    link.remove();
    backupStatusNode.textContent =
      `已生成备份文件 · 响应 ${responses.length} 条 · 协议任务 ${tasks.length} 条 · 冲突 ${conflicts.length} 条。请确认浏览器已保存文件。`;
  } catch (error) {
    backupStatusNode.textContent = "导出失败 · " + (error?.message || String(error));
    console.error("CLEA local backup export failed", error);
  } finally {
    if (objectUrl) setTimeout(() => URL.revokeObjectURL(objectUrl), 30000);
    exportBackupButton.disabled = false;
  }
}
exportBackupButton?.addEventListener("click", exportLocalBackup);

async function checkNativeHost() {
  nativeCheckButton.disabled = true;
  nativeStatusNode.textContent = "正在连接 Windows Native Host…";
  try {
    const response = await browser.runtime.sendMessage(
      messageContract.request(messageContract.TYPES.NATIVE_HOST_CHECK)
    );
    if (!response?.ok) {
      nativeStatusNode.textContent = "连接失败 · " + (response?.error?.code || "UNKNOWN") +
        (response?.error?.stage ? " · " + response.error.stage : "");
      return;
    }
    const data = response.data;
    nativeStatusNode.textContent = "连接成功 · Host " + data.host_version +
      " · 能力：" + data.capabilities.join(", ") +
      " · 执行：" + (data.execution_enabled ? "开启（拒绝）" : "关闭");
  } catch (error) {
    nativeStatusNode.textContent = "连接失败 · " + (error?.message || "未知错误");
    console.error("CLEA Native Host check failed", error);
  } finally {
    nativeCheckButton.disabled = false;
  }
}
nativeCheckButton?.addEventListener("click", checkNativeHost);

globalThis.CLEA_DIAGNOSTICS = Object.freeze({ checkInternalConnections, checkNativeHost });

function contentItemsOf(record) {
  return Array.isArray(record?.target_blocks) && record.target_blocks.length
    ? record.target_blocks
    : (Array.isArray(record?.content) ? record.content : []);
}

function textContentOf(record) {
  return contentItemsOf(record).filter(item => item.type === "text")
    .map(item => item.text || "").join("\n");
}

function fullContentOf(record) {
  const sections = [];
  for (const item of contentItemsOf(record)) {
    if (item.type === "text" && item.text) sections.push(item.text);
    else if (item.type === "code" && item.text) sections.push(`\n\n${item.language ? "[" + item.language + "]" : "[代码]"}\n${item.text}`);
    else if (item.type === "writing_block" && item.text) sections.push(`\n\n[写作块]\n${item.text}`);
    else if (item.type === "link" && item.url) sections.push(`\n链接：${item.label || item.url}\n${item.url}`);
    else if (item.type === "image") sections.push(`\n[图片] ${item.alt || item.source || "未提供描述"}`);
    else if (item.type === "file") sections.push(`\n[附件] ${item.name || "未命名文件"}${item.url ? "\n" + item.url : ""}${item.mime_type ? "\nMIME： " + item.mime_type : ""}${item.size_bytes != null ? "\n大小： " + item.size_bytes + " bytes" : ""}\n采集状态： ${item.acquisition_status || "metadata_only"}`);
    else if (item.type === "table" && Array.isArray(item.rows)) sections.push("\n[表格]\n" + item.rows.map(row => row.join(" | ")).join("\n"));
  }
  return sections.join("");
}

async function copyText(value) {
  if (navigator.clipboard?.writeText) return navigator.clipboard.writeText(value);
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

function renderTasks(tasks, observations = []) {
  const resultCount = tasks.length + observations.length;
  taskCountNode.textContent = String(resultCount);
  diagnosticState.taskCount = resultCount;
  tasksNode.replaceChildren();
  if (!tasks.length && !observations.length) {
    const empty = document.createElement("p");
    empty.className = "empty";
    empty.textContent = "尚未发现 CLEA 协议任务";
    tasksNode.append(empty);
    diagnosticState.targetFound = false;
    diagnosticState.targetStatus = "无记录";
    diagnosticState.targetHostStatus = "无回执";
    diagnosticState.renderedCards = 0;
    renderDiagnostics();
    return;
  }
  [...observations].reverse().forEach(observation => {
    const card = document.createElement("article");
    card.className = "protocol-task protocol-observation";
    const title = document.createElement("strong");
    title.textContent = observation.title || "发现 CLEA 协议响应";
    const status = document.createElement("span");
    status.className = "protocol-status pending-policy";
    status.textContent = "待完成确认 · 不可执行";
    const detail = document.createElement("div");
    detail.className = "meta";
    detail.textContent = [
      observation.task_id || "任务 ID 未读取",
      observation.response_id || "无 response_id",
      observation.reason || "生成完成状态尚未确认"
    ].join(" · ");
    card.append(title, status, detail);
    tasksNode.append(card);
  });
  [...tasks].reverse().forEach(task => {
    const card = document.createElement("article");
    card.className = "protocol-task";
    const title = document.createElement("strong");
    title.textContent = task.title || "未命名任务";
    const status = document.createElement("span");
    const policyDecision = task.policy_evaluation;
    const statusClass = task.status === "validated" ? "validated"
      : task.status === "pending_policy" ? "pending-policy"
      : task.status === "conflict" ? "conflict" : "rejected";
    status.className = "protocol-status " + statusClass;
    status.textContent = task.host_receipt?.status === "received"
      ? (policyDecision?.decision === "deny"
        ? "Windows 已登记（未执行）；本地策略仍拒绝"
        : "Windows 已登记（未执行）")
      : task.status === "validated"
        ? (policyDecision ? "策略处理异常（未执行）" : "协议验证通过（待策略评估）")
        : task.status === "pending_policy"
          ? "策略候选匹配（未获执行授权）"
          : task.status === "conflict"
            ? "task_id 冲突（禁止执行）"
            : policyDecision
              ? "本地策略拒绝 · " + (policyDecision.code || "DENIED")
              : "协议结构拒绝";
    const detail = document.createElement("div");
    detail.className = "meta";
    detail.textContent = [
      task.task_id || "无 task_id",
      policyDecision?.message || task.error || "等待后续本地策略检查"
    ].join(" · ");
    card.append(title, status, detail);

    if (task.host_receipt?.status === "received") {
      const receipt = document.createElement("div");
      receipt.className = "meta";
      receipt.textContent = "Host 回执 · " +
        (task.host_receipt.duplicate ? "重复任务，沿用原登记" : "首次登记") +
        " · 执行：关闭";
      card.append(receipt);
      if (task.host_status) {
        const hostStatus = document.createElement("div");
        hostStatus.className = "meta";
        hostStatus.textContent = task.host_status.found
          ? "Windows 状态 · " + task.host_status.status + " · 执行：关闭"
          : "Windows 状态 · 未找到该任务";
        card.append(hostStatus);
      }
      if (task.host_result?.found && task.host_result.result) {
        const result = task.host_result.result;
        const resultNode = document.createElement("div");
        resultNode.className = "meta";
        resultNode.textContent = (result.result_kind === "mock" ? "Windows MOCK 模拟结果 · " : "Windows 结果报告 · ") + result.outcome +
          " · " + result.summary + " · 未验证执行真实性";
        card.append(resultNode);
        if (result.output) {
          const outputNode = document.createElement("pre");
          outputNode.className = "result-output";
          outputNode.textContent = result.output;
          card.append(outputNode);
        }
        if (result.error) {
          const errorNode = document.createElement("pre");
          errorNode.className = "result-output";
          errorNode.textContent = result.error;
          card.append(errorNode);
        }
      } else if (task.host_result?.found === false) {
        const noResult = document.createElement("div");
        noResult.className = "meta";
        noResult.textContent = "Windows 结果 · 暂无结果记录";
        card.append(noResult);
      }
      const resultQuery = document.createElement("button");
      resultQuery.type = "button";
      resultQuery.className = "action-button";
      resultQuery.textContent = "查询 Windows 任务结果";
      resultQuery.addEventListener("click", async () => {
        resultQuery.disabled = true;
        resultQuery.textContent = "正在查询结果…";
        try {
          const response = await browser.runtime.sendMessage(
            messageContract.request(messageContract.TYPES.NATIVE_TASK_RESULT_QUERY, {
              task_id: task.task_id
            })
          );
          if (!response?.ok) {
            resultQuery.textContent = "结果查询失败 · " + (response?.error?.code || "UNKNOWN");
            resultQuery.disabled = false;
            return;
          }
          resultQuery.textContent = response.data.found
            ? "结果已同步"
            : "暂无 Windows 结果";
          await load();
        } catch (error) {
          resultQuery.textContent = "结果查询失败";
          resultQuery.disabled = false;
          console.error("CLEA task result query failed", error);
        }
      });
      card.append(resultQuery);
      if (task.host_result?.found === true && task.host_result?.result) {
        const draftButton = document.createElement("button");
        draftButton.type = "button";
        draftButton.className = "action-button";
        draftButton.textContent = "准备回填到 ChatGPT 草稿";
        draftButton.addEventListener("click", async () => {
          draftButton.disabled = true;
          draftButton.textContent = "正在检查输入框…";
          try {
            const response = await browser.runtime.sendMessage(
              messageContract.request(messageContract.TYPES.DRAFT_PREPARE, { task_id: task.task_id })
            );
            if (!response?.ok) {
              const code = response?.error?.code || "UNKNOWN";
              draftButton.textContent = code === "COMPOSER_NOT_EMPTY"
                ? "输入框已有内容，未覆盖" : "回填失败 · " + code;
              draftButton.disabled = false;
              return;
            }
            draftButton.textContent = "草稿已回填（未发送）";
            const notice = document.createElement("div");
            notice.className = "meta";
            notice.textContent = "已写入当前 ChatGPT 输入框；执行真实性未验证；请检查后自行发送。";
            card.insertBefore(notice, draftButton);
            draftButton.disabled = false;
          } catch (error) {
            draftButton.textContent = "回填失败";
            draftButton.disabled = false;
            console.error("CLEA result draft insertion failed", error);
          }
        });
        card.append(draftButton);
      }
      const query = document.createElement("button");
      query.type = "button";
      query.className = "action-button";
      query.textContent = "查询 Windows 任务状态";
      query.addEventListener("click", async () => {
        query.disabled = true;
        query.textContent = "正在查询…";
        try {
          const response = await browser.runtime.sendMessage(
            messageContract.request(messageContract.TYPES.NATIVE_TASK_QUERY, {
              task_id: task.task_id
            })
          );
          if (!response?.ok) {
            query.textContent = "查询失败 · " + (response?.error?.code || "UNKNOWN");
            query.disabled = false;
            return;
          }
          query.textContent = response.data.found
            ? "状态已同步 · " + response.data.task.status
            : "Windows 未找到该任务";
          await load();
        } catch (error) {
          query.textContent = "查询失败";
          query.disabled = false;
          console.error("CLEA task status query failed", error);
        }
      });
      card.append(query);
    } else if (task.task &&
        ["pending_policy", "rejected"].includes(task.status) &&
        policyDecision &&
        ["allow_candidate", "deny"].includes(policyDecision.decision) &&
        policyDecision.execution_allowed === false &&
        policyDecision.requires_confirmation === true) {
      const send = document.createElement("button");
      send.type = "button";
      send.className = "action-button";
      send.textContent = policyDecision.decision === "deny"
        ? "仅登记结构有效任务（不执行）"
        : "登记到 Windows（不执行）";
      send.addEventListener("click", async () => {
        send.disabled = true;
        send.textContent = "正在登记…";
        try {
          const response = await browser.runtime.sendMessage(
            messageContract.request(messageContract.TYPES.NATIVE_TASK_SUBMIT, {
              task_id: task.task_id
            })
          );
          if (!response?.ok) {
            send.textContent = "登记失败 · " + (response?.error?.code || "UNKNOWN");
            send.disabled = false;
            return;
          }
          send.textContent = "Windows 已登记（未执行）";
          await load();
        } catch (error) {
          send.textContent = "登记失败";
          send.disabled = false;
          console.error("CLEA task registration failed", error);
        }
      });
      card.append(send);
      if (task.host_submission_error?.message) {
        const failure = document.createElement("div");
        failure.className = "meta";
        failure.textContent = "上次登记失败 · " + task.host_submission_error.message;
        card.append(failure);
      }
    }
    tasksNode.append(card);
  });
  const target = tasks.find(task => task.task_id === TARGET_DIAGNOSTIC_TASK_ID);
  diagnosticState.targetFound = Boolean(target);
  diagnosticState.targetStatus = target?.status || "无记录";
  diagnosticState.targetHostStatus = target?.host_status?.found
    ? target.host_status.status
    : target?.host_receipt?.status
      ? "回执：" + target.host_receipt.status
      : "无回执";
  diagnosticState.renderedCards = tasksNode.querySelectorAll(".protocol-task").length;
  renderDiagnostics();
}

function renderProtocolLogs(logs) {
  const entries = Array.isArray(logs) ? [...logs].reverse() : [];
  diagnosticState.protocolLogs = Array.isArray(logs) ? [...logs] : [];
  refreshGenerationDiagnosticExport();
  if (protocolLogCountNode) protocolLogCountNode.textContent = String(entries.length);
  if (!protocolLogsNode) return;
  protocolLogsNode.replaceChildren();
  if (!entries.length) {
    const empty = document.createElement("p");
    empty.className = "empty";
    empty.textContent = "尚无协议识别运行日志";
    protocolLogsNode.append(empty);
    return;
  }
  for (const entry of entries) {
    const row = document.createElement("article");
    row.className = "protocol-log";
    const heading = document.createElement("strong");
    heading.textContent = [entry.outcome || "unknown", entry.code || "NO_CODE", entry.role || "unknown"].join(" · ");
    const detail = document.createElement("div");
    detail.textContent = [
      entry.checked_at ? new Date(entry.checked_at).toLocaleString() : "时间未知",
      entry.response_id || "无 response_id",
      entry.completion_status || "完成状态未知",
      entry.task_id || "无 task_id"
    ].join(" · ");
    const reason = document.createElement("div");
    reason.textContent = entry.reason || "无详细原因";
    row.append(heading, detail, reason);
    protocolLogsNode.append(row);
  }
}

function renderRecords(records) {
  diagnosticState.responseCount = records.length;
  countNode.textContent = String(records.length);
  recordsNode.replaceChildren();
  if (!records.length) {
    const empty = document.createElement("p");
    empty.className = "empty";
    empty.textContent = "等待 ChatGPT 页面响应……";
    recordsNode.append(empty);
    return;
  }
  [...records].reverse().forEach(record => {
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
    const expand = document.createElement("button");
    expand.type = "button";
    expand.className = "action-button";
    expand.textContent = "展开全文";
    expand.addEventListener("click", () => {
      const expanded = preview.classList.toggle("expanded");
      expand.textContent = expanded ? "收起内容" : "展开全文";
    });
    const copy = document.createElement("button");
    copy.type = "button";
    copy.className = "action-button";
    copy.textContent = "复制完整内容";
    copy.addEventListener("click", async () => {
      try {
        await copyText(fullContentOf(record));
        copy.textContent = "已复制";
      } catch (error) {
        copy.textContent = "复制失败";
        console.error("CLEA clipboard copy failed", error);
      }
      window.setTimeout(() => { copy.textContent = "复制完整内容"; }, 1800);
    });
    actions.append(expand, copy);
    const meta = document.createElement("div");
    meta.className = "meta";
    meta.textContent = new Date(record.captured_at).toLocaleString() +
      " · " + record.content.length + " 个内容片段 · " + [...body].length + " 字";
    article.append(title, preview, actions, meta);
    recordsNode.append(article);
  });
}

async function load() {
  diagnosticState.loadStatus = "正在读取…";
  diagnosticState.error = "";
  renderDiagnostics();
  try {
    const stored = await browser.storage.local.get([
      STORAGE_KEY, TASK_STORAGE_KEY, TASK_CONFLICT_KEY,
      PROTOCOL_DIAGNOSTIC_KEY, PROTOCOL_OBSERVATION_KEY
    ]);
    renderRecords(Array.isArray(stored[STORAGE_KEY]) ? stored[STORAGE_KEY] : []);
    const tasks = Array.isArray(stored[TASK_STORAGE_KEY]) ? stored[TASK_STORAGE_KEY] : [];
    const conflicts = Array.isArray(stored[TASK_CONFLICT_KEY]) ? stored[TASK_CONFLICT_KEY] : [];
    const observations = Array.isArray(stored[PROTOCOL_OBSERVATION_KEY]) ? stored[PROTOCOL_OBSERVATION_KEY] : [];
    renderProtocolLogs(stored[PROTOCOL_DIAGNOSTIC_KEY] || []);
    diagnosticState.loadStatus = "成功";
    renderTasks([...tasks, ...conflicts], observations);
    renderDiagnostics();
  } catch (error) {
    diagnosticState.loadStatus = "失败";
    diagnosticState.error = error?.message || String(error);
    renderDiagnostics();
    console.error("CLEA sidebar storage load failed", error);
    if (tasksNode) {
      const failure = document.createElement("p");
      failure.className = "empty";
      failure.textContent = "读取任务失败：" + diagnosticState.error;
      tasksNode.replaceChildren(failure);
    }
  }
}

browser.storage.onChanged.addListener((changes, area) => {
  if (area !== "local") return;
  if (changes[STORAGE_KEY]) renderRecords(changes[STORAGE_KEY].newValue || []);
  if (changes["clea.generationDiagnostics"]) loadGenerationDiagnostics();
  if (changes[PROTOCOL_DIAGNOSTIC_KEY]) renderProtocolLogs(changes[PROTOCOL_DIAGNOSTIC_KEY].newValue || []);
  if (changes[TASK_STORAGE_KEY] || changes[TASK_CONFLICT_KEY] || changes[PROTOCOL_OBSERVATION_KEY]) {
    browser.storage.local.get([TASK_STORAGE_KEY, TASK_CONFLICT_KEY, PROTOCOL_OBSERVATION_KEY])
      .then(stored => renderTasks([
        ...(stored[TASK_STORAGE_KEY] || []),
        ...(stored[TASK_CONFLICT_KEY] || [])
      ], stored[PROTOCOL_OBSERVATION_KEY] || []));
  }
});


copyGenerationDiagnosticButton?.addEventListener("click", async () => {
  if (!diagnosticState.generationDiagnostic) return;
  copyGenerationDiagnosticButton.disabled = true;
  try {
    await copyText(JSON.stringify(diagnosticState.generationDiagnostic, null, 2));
    if (generationDiagnosticCopyStatus) generationDiagnosticCopyStatus.textContent = "诊断数据已复制";
  } catch (error) {
    if (generationDiagnosticCopyStatus) generationDiagnosticCopyStatus.textContent =
      "复制失败 · " + (error?.message || String(error));
    console.error("CLEA generation diagnostic export failed", error);
  } finally {
    copyGenerationDiagnosticButton.disabled = !diagnosticState.generationDiagnostic;
  }
});

async function clearLocalCollections(keys, promptText, statusNode) {
  if (!window.confirm(promptText)) return;
  try {
    await browser.storage.local.set(Object.fromEntries(keys.map(key => [key, []])));
    if (statusNode) statusNode.textContent = "已清空";
    await load();
  } catch (error) {
    if (statusNode) statusNode.textContent = "清空失败 · " + (error?.message || String(error));
    console.error("CLEA local collection clearing failed", error);
  }
}
document.getElementById("clear-responses")?.addEventListener("click", () =>
  clearLocalCollections([STORAGE_KEY], "确定清空已采集响应数据？此操作不可撤销。", document.getElementById("clear-responses-status")));
document.getElementById("clear-protocol-results")?.addEventListener("click", () =>
  clearLocalCollections([TASK_STORAGE_KEY, TASK_CONFLICT_KEY, PROTOCOL_OBSERVATION_KEY],
    "确定清空协议识别结果和待确认观察？原始响应数据会保留。", document.getElementById("clear-protocol-results-status")));
document.getElementById("clear-protocol-logs")?.addEventListener("click", () =>
  clearLocalCollections([PROTOCOL_DIAGNOSTIC_KEY], "确定清空协议识别运行日志？", document.getElementById("clear-protocol-logs-status")));


async function runConversationNavigation(mode) {
  const nextButton = document.getElementById("navigation-next");
  const continueButton = document.getElementById("navigation-continue");
  const status = document.getElementById("navigation-status");
  const buttons = [nextButton, continueButton].filter(Boolean);
  if (!messageContract || typeof globalThis.CLEA_BUILD_CONVERSATION_NAVIGATION_DRAFT !== "function") {
    if (status) status.textContent = "对话导航模块未加载";
    return;
  }

  buttons.forEach(button => { button.disabled = true; });
  if (status) status.textContent = "正在读取当前对话…";
  try {
    const tabs = await browser.tabs.query({ active: true, lastFocusedWindow: true });
    const tab = tabs.find(item => {
      try {
        const url = new URL(item.url || "");
        return Number.isInteger(item.id) && url.protocol === "https:" &&
          ["chatgpt.com", "chat.openai.com"].includes(url.hostname);
      } catch { return false; }
    });
    if (!tab) throw new Error("请先切换到 ChatGPT 对话页面");

    const activeUrl = new URL(tab.url);
    const match = activeUrl.pathname.match(/\/c\/([^/]+)/);
    const conversationId = match?.[1] || null;
    if (!conversationId) throw new Error("无法识别当前 ChatGPT 对话，请打开具体对话后重试");

    const stored = await browser.storage.local.get(STORAGE_KEY);
    const records = Array.isArray(stored[STORAGE_KEY]) ? stored[STORAGE_KEY] : [];
    const draft = globalThis.CLEA_BUILD_CONVERSATION_NAVIGATION_DRAFT(
      records, mode, conversationId
    );
    if (!draft) throw new Error("当前对话尚无足够的已捕获内容，请等待 CLEA 完成采集");

    const response = await browser.tabs.sendMessage(tab.id, messageContract.request(
      messageContract.TYPES.CONTENT_DRAFT_INSERT, { draft }
    ));
    if (!response?.ok) {
      const code = response?.error?.code || "DRAFT_INSERT_FAILED";
      if (code === "COMPOSER_NOT_EMPTY") {
        throw new Error("ChatGPT 输入框已有内容，未覆盖原文");
      }
      if (code === "CONTENT_RECEIVER_UNAVAILABLE") {
        throw new Error("ChatGPT 页面接收端不可用，请刷新页面后重试");
      }
      throw new Error(response?.error?.message || code);
    }
    if (status) status.textContent = (mode === "next" ? "下一步" : "继续") +
      "草稿已填入输入框（未发送）";
  } catch (error) {
    if (status) status.textContent = error?.message || String(error);
  } finally {
    buttons.forEach(button => { button.disabled = false; });
  }
}

document.getElementById("navigation-next")?.addEventListener("click", () =>
  runConversationNavigation("next"));
document.getElementById("navigation-continue")?.addEventListener("click", () =>
  runConversationNavigation("continue"));

load();
loadGenerationDiagnostics();
checkInternalConnections();
