// 侧边栏 UI：从扩展本地存储读取响应、协议诊断和任务状态，并分别渲染各类记录。
const STORAGE_KEY = "clea.responses";
const TASK_STORAGE_KEY = "clea.protocolTasks";
const TASK_CONFLICT_KEY = "clea.protocolTaskConflicts";
const PROTOCOL_OBSERVATION_KEY = "clea.protocolObservations";
const PROTOCOL_DIAGNOSTIC_KEY = "clea.protocolDiagnostics";
const GENERATION_DIAGNOSTIC_KEY = "clea.generationDiagnostics";
const RESPONSE_FLOW_DIAGNOSTIC_KEY = "clea.responseFlowDiagnostics";
const POWERSHELL_WORKING_DIRECTORY_KEY = "clea.powershellWorkingDirectory";
const DEFAULT_POWERSHELL_WORKING_DIRECTORY = "D:\\workspace.git\\local_agent";
const workingDirectoryInput = document.getElementById("powershell-working-directory");
const saveWorkingDirectoryButton = document.getElementById("save-working-directory");
const workingDirectoryStatusNode = document.getElementById("working-directory-status");
const responseFlowNode = document.getElementById("response-flow-diagnostics");
const clearResponseFlowDiagnosticsButton = document.getElementById("clear-response-flow-diagnostics");
const responseFlowDiagnosticsStatusNode = document.getElementById("response-flow-diagnostics-status");
const recordsNode = document.getElementById("records");
const countNode = document.getElementById("count");
const tasksNode = document.getElementById("protocol-tasks");
const powershellHistoryNode = document.getElementById("powershell-history");
const powershellCommandCountNode = document.getElementById("powershell-command-count");
const powershellSessionStatusNode = document.getElementById("powershell-session-status");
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
const generationDiagnosticNode = document.getElementById("generation-diagnostic");
const refreshGenerationDiagnosticButton = document.getElementById("refresh-generation-diagnostic");
const copyGenerationDiagnosticButton = document.getElementById("copy-generation-diagnostic");
const generationDiagnosticCopyStatusNode = document.getElementById("generation-diagnostic-copy-status");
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
  generationDiagnostic: null,
  pageGenerationDiagnostic: null,
  generationDiagnosticEvents: null,
  composerDiagnostic: null,
  protocolLogs: []
};
if (extensionIdNode) extensionIdNode.textContent = browser.runtime.id;


// Tab 切换只改变面板可见性，不卸载页面节点、不重置任务或执行状态。
function initializeTabs() {
  const buttons = [...document.querySelectorAll(".tab-button[data-tab]")];
  const panels = [...document.querySelectorAll(".tab-panel[data-panel]")];
  function activate(name) {
    for (const button of buttons) {
      const active = button.dataset.tab === name;
      button.classList.toggle("is-active", active);
      button.setAttribute("aria-selected", String(active));
      button.tabIndex = active ? 0 : -1;
    }
    for (const panel of panels) panel.hidden = panel.dataset.panel !== name;
  }
  for (const button of buttons) {
    button.addEventListener("click", () => activate(button.dataset.tab));
  }
  activate("powershell");
}
initializeTabs();

// Load and persist the Windows working directory used by newly recognized PowerShell tasks.
function isValidWindowsWorkingDirectory(value) {
  return typeof value === "string" &&
    /^[A-Za-z]:\\/.test(value.trim()) &&
    !/[<>:"|?*]/.test(value.trim().slice(3)) &&
    value.trim().length <= 512;
}
let configuredPowerShellWorkingDirectory = DEFAULT_POWERSHELL_WORKING_DIRECTORY;

async function loadPowerShellWorkingDirectory() {
  if (!workingDirectoryInput) return;
  try {
    const stored = await browser.storage.local.get(POWERSHELL_WORKING_DIRECTORY_KEY);
    const configured = stored[POWERSHELL_WORKING_DIRECTORY_KEY];
    configuredPowerShellWorkingDirectory = isValidWindowsWorkingDirectory(configured)
      ? configured : DEFAULT_POWERSHELL_WORKING_DIRECTORY;
    workingDirectoryInput.value = configuredPowerShellWorkingDirectory;
    if (!configured) {
      await browser.storage.local.set({
        [POWERSHELL_WORKING_DIRECTORY_KEY]: DEFAULT_POWERSHELL_WORKING_DIRECTORY
      });
    }
    if (workingDirectoryStatusNode) workingDirectoryStatusNode.textContent = "当前设置仅用于新生成的任务";
  } catch (error) {
    if (workingDirectoryStatusNode) workingDirectoryStatusNode.textContent =
      "读取设置失败 · " + (error?.message || String(error));
  }
}
saveWorkingDirectoryButton?.addEventListener("click", async () => {
  const value = workingDirectoryInput?.value?.trim() || "";
  if (!isValidWindowsWorkingDirectory(value)) {
    if (workingDirectoryStatusNode) workingDirectoryStatusNode.textContent =
      "路径无效：请输入 Windows 绝对路径，例如 D:\\workspace.git\\local_agent";
    return;
  }
  saveWorkingDirectoryButton.disabled = true;
  if (workingDirectoryStatusNode) workingDirectoryStatusNode.textContent = "正在保存…";
  try {
    await browser.storage.local.set({ [POWERSHELL_WORKING_DIRECTORY_KEY]: value });
    configuredPowerShellWorkingDirectory = value;
    if (workingDirectoryStatusNode) workingDirectoryStatusNode.textContent =
      "已保存；仅新识别的 PowerShell 任务使用此目录";
  } catch (error) {
    if (workingDirectoryStatusNode) workingDirectoryStatusNode.textContent =
      "保存失败 · " + (error?.message || String(error));
  } finally {
    saveWorkingDirectoryButton.disabled = false;
  }
});
loadPowerShellWorkingDirectory();

// 根据当前诊断数据刷新可复制/导出的诊断内容，不参与协议判定。
function refreshGenerationDiagnosticExport() {
  const builder = globalThis.CLEA_GENERATION_DIAGNOSTIC_EXPORT;
  diagnosticState.generationDiagnostic = builder?.build({
    pageState: diagnosticState.pageGenerationDiagnostic,
    composerDiagnostic: diagnosticState.composerDiagnostic,
    eventSnapshot: diagnosticState.generationDiagnosticEvents,
    protocolLogs: diagnosticState.protocolLogs
  }) || null;
  if (generationDiagnosticNode) {
    generationDiagnosticNode.textContent = diagnosticState.generationDiagnostic
      ? JSON.stringify(diagnosticState.generationDiagnostic, null, 2)
      : "未获取到诊断数据；请确认当前活动标签页为 ChatGPT 并刷新页面。";
  }
  if (copyGenerationDiagnosticButton) {
    copyGenerationDiagnosticButton.disabled = !diagnosticState.generationDiagnostic;
  }
  if (generationDiagnosticCopyStatusNode) {
    generationDiagnosticCopyStatusNode.textContent = diagnosticState.generationDiagnostic
      ? "诊断数据已就绪"
      : "尚无可复制的诊断数据";
  }
}

// 将内部连接、采集数量和目标任务等状态摘要显示在诊断区域。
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

// 分别检查 content script、background 和必要组件的连接状态。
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
    const pageContent = page?.data?.content || {};
    diagnosticState.pageGenerationDiagnostic = pageContent.generation_diagnostic || null;
    diagnosticState.composerDiagnostic = pageContent.composer_diagnostic || null;
    diagnosticState.generationDiagnosticEvents = pageContent.generation_diagnostic_events || null;
    refreshGenerationDiagnosticExport();
  } catch (error) {
    statusNode.textContent = "扩展通信失败 · " + (error?.message || "未知错误");
    console.error("CLEA internal messaging check failed", error);
  }
}

// 导出当前本地诊断与记录备份，供用户离线检查。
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


// PowerShell commands are queued from persisted task records and reviewed one at a time.
const powershellComposer = document.getElementById("powershell-composer");
const powershellCommandDraft = document.getElementById("powershell-command-draft");
const powershellComposerStatus = document.getElementById("powershell-composer-status");
const executePowerShellCommandButton = document.getElementById("execute-powershell-command");
const skipPowerShellCommandButton = document.getElementById("skip-powershell-command");
const acknowledgeUnknownPowerShellCommandButton = document.getElementById("acknowledge-unknown-powershell-command");
const powerShellCurrentLabel = document.getElementById("powershell-current-label");
const powerShellQueuePosition = document.getElementById("powershell-queue-position");
const powerShellHostStatus = document.getElementById("powershell-host-status");
const HOST_SESSION_STORAGE_KEY = "clea.hostSessionState";

function renderHostSessionState(state) {
  if (!powerShellHostStatus) return;
  if (!state || typeof state !== "object") {
    powerShellHostStatus.textContent = "Native Host · 尚未连接";
    powerShellHostStatus.dataset.state = "unknown";
    return;
  }
  const generation = Number.isInteger(state.generation) ? state.generation : 0;
  const instance = typeof state.host_instance_id === "string" && state.host_instance_id
    ? " · 实例 " + state.host_instance_id.slice(0, 12) : "";
  if (state.connected === true) {
    const context = state.powershell_context_preserved === true ? "上下文已保留"
      : state.powershell_context_preserved === false ? "上下文未保留" : "上下文状态未知";
    powerShellHostStatus.textContent = "Native Host · 已连接 · 代际 " + generation + instance + " · " + context;
    powerShellHostStatus.dataset.state = "connected";
  } else {
    const event = state.event_type === "host_disconnected" ? "连接已断开" : "当前未连接";
    powerShellHostStatus.textContent = "Native Host · " + event + " · 最近代际 " + generation + instance;
    powerShellHostStatus.dataset.state = "disconnected";
  }
}
let activePowerShellQueueTask = null;
let powerShellQueueTasks = [];
const powerShellResultRecoveryInFlight = new Set();
const POWERSHELL_RESULT_RECOVERY_RETRY_MS = 15000;
// cls/clear hides terminal history persistently without deleting task or result records.
const POWERSHELL_HIDDEN_HISTORY_KEY = "clea.powershellHiddenHistoryTaskIds";
const hiddenPowerShellHistoryTaskIds = new Set();

function compactMiddlePath(value, maxLength = 42) {
  if (value.length <= maxLength) return value;
  const available = Math.max(8, maxLength - 3);
  const left = Math.ceil(available / 2);
  const right = Math.floor(available / 2);
  return value.slice(0, left) + "..." + value.slice(-right);
}

function renderPowerShellQueue(tasks) {
  powerShellQueueTasks = tasks.filter(task =>
    task.source_kind === "powershell_code_block" &&
    (task.status === "pending_confirmation" || task.status === "review_approved") &&
    task.queue_disposition !== "acknowledged_unknown" &&
    task.queue_disposition !== "abandoned_unknown_session" &&
    !["completed", "failed", "timed_out"].includes(task.host_execution_result?.status)
  );
  const current = powerShellQueueTasks[0] || null;
  const changed = current?.task_id !== activePowerShellQueueTask?.task_id;
  if (changed) {
    activePowerShellQueueTask = current;
    if (powershellCommandDraft) {
      powershellCommandDraft.value = current?.task?.parameters?.script || current?.raw || "";
    }
  }
  if (powerShellCurrentLabel) powerShellCurrentLabel.textContent = "";
  const pathPrompt = document.getElementById("powershell-path-prompt");
  if (pathPrompt) {
    const parameters = current?.task?.parameters || {};
    const workingDirectory = parameters.working_directory || parameters.cwd ||
      current?.working_directory || current?.workingDirectory ||
      configuredPowerShellWorkingDirectory;
    pathPrompt.textContent = "当前路径：> " + (workingDirectory
      ? compactMiddlePath(String(workingDirectory), 42)
      : "路径未设置");
    pathPrompt.title = workingDirectory ? String(workingDirectory) : "";
  }
  if (powerShellQueuePosition) powerShellQueuePosition.textContent = current
    ? "1 / " + powerShellQueueTasks.length
    : "0 / 0";
  // The editor is also an interactive terminal when the captured queue is empty.
  if (powershellCommandDraft) powershellCommandDraft.disabled = false;
  if (executePowerShellCommandButton) executePowerShellCommandButton.disabled = Boolean(current) &&
    (current.status !== "pending_confirmation" &&
      !(current.status === "review_approved" && current.execution_intent?.execution_intent_id));
  if (executePowerShellCommandButton && current?.status === "review_approved") {
    executePowerShellCommandButton.textContent = current.execution_intent?.execution_intent_id
      ? "查询执行结果"
      : "重试执行请求";
  } else if (executePowerShellCommandButton) {
    executePowerShellCommandButton.textContent = current ? "执行当前命令" : "执行命令";
  }
  if (skipPowerShellCommandButton) skipPowerShellCommandButton.disabled = !current ||
    current.status !== "pending_confirmation";
  const canAcknowledgeUnknown = current?.execution_result_recovery?.status === "unknown" &&
    current?.host_execution_result?.status === "unknown" &&
    current?.host_execution_result?.queue_release_safe === true;
  if (acknowledgeUnknownPowerShellCommandButton) {
    acknowledgeUnknownPowerShellCommandButton.hidden = !canAcknowledgeUnknown;
    acknowledgeUnknownPowerShellCommandButton.disabled = !canAcknowledgeUnknown;
  }
  if (powershellComposerStatus) {
    const recoveryStatus = current?.execution_result_recovery?.status;
    powershellComposerStatus.textContent = recoveryStatus === "unknown"
      ? "执行结果未知；为防止重复执行，队列已暂停"
      : recoveryStatus === "running"
        ? "Host 仍报告命令正在执行；不会重复派发"
        : recoveryStatus === "not_found"
          ? "Host 尚未找到执行记录；不会自动重放，队列保持暂停"
          : "";
  }
}

async function sendPowerShellTaskMessage(type, payload) {
  const response = await browser.runtime.sendMessage(messageContract.request(type, payload));
  if (!response?.ok) throw new Error(response?.error?.message || response?.error?.code || "PowerShell 任务处理失败");
  return response.data;
}

async function recoverPowerShellExecutionResults(tasks) {
  const now = Date.now();
  const candidates = tasks.filter(task => {
    if (task.source_kind !== "powershell_code_block" || task.status !== "review_approved" ||
        typeof task.execution_intent?.execution_intent_id !== "string" ||
        ["completed", "failed", "timed_out"].includes(task.host_execution_result?.status)) return false;
    const lastQuery = Date.parse(task.execution_result_recovery?.queried_at || "");
    return !Number.isFinite(lastQuery) || now - lastQuery >= POWERSHELL_RESULT_RECOVERY_RETRY_MS;
  });
  for (const task of candidates) {
    if (powerShellResultRecoveryInFlight.has(task.task_id)) continue;
    powerShellResultRecoveryInFlight.add(task.task_id);
    try {
      const response = await browser.runtime.sendMessage(messageContract.request(
        messageContract.TYPES.NATIVE_POWERSHELL_EXECUTION_RESULT_QUERY,
        { task_id: task.task_id }
      ));
      if (!response?.ok && activePowerShellQueueTask?.task_id === task.task_id &&
          powershellComposerStatus) {
        powershellComposerStatus.textContent =
          "执行结果恢复查询失败；队列保持暂停 · " +
          (response?.error?.message || response?.error?.code || "Native Host 不可用");
      }
    } catch (error) {
      if (activePowerShellQueueTask?.task_id === task.task_id && powershellComposerStatus) {
        powershellComposerStatus.textContent =
          "执行结果恢复查询失败；队列保持暂停 · " + (error?.message || String(error));
      }
    } finally {
      powerShellResultRecoveryInFlight.delete(task.task_id);
    }
  }
}

acknowledgeUnknownPowerShellCommandButton?.addEventListener("click", async () => {
  const task = activePowerShellQueueTask;
  if (!task || task.execution_result_recovery?.status !== "unknown" ||
      task.host_execution_result?.status !== "unknown" ||
      task.host_execution_result?.queue_release_safe !== true) return;

  acknowledgeUnknownPowerShellCommandButton.disabled = true;
  executePowerShellCommandButton.disabled = true;
  skipPowerShellCommandButton.disabled = true;
  if (powershellComposerStatus) {
    powershellComposerStatus.textContent =
      "正在记录未知结果确认；不会修改执行记录，也不会重放命令…";
  }
  try {
    const stored = await browser.storage.local.get(TASK_STORAGE_KEY);
    const tasks = Array.isArray(stored[TASK_STORAGE_KEY]) ? [...stored[TASK_STORAGE_KEY]] : [];
    const groupId = typeof task.task_group_id === "string" ? task.task_group_id : null;
    let updated = 0;
    const next = tasks.map(item => {
      const matches = groupId
        ? item.task_group_id === groupId
        : item.task_id === task.task_id;
      if (!matches) return item;
      updated += 1;
      return {
        ...item,
        queue_disposition: groupId
          ? "abandoned_unknown_session"
          : "acknowledged_unknown",
        queue_disposition_at: new Date().toISOString(),
        queue_disposition_reason: "user_acknowledged_unknown_execution_outcome"
      };
    });
    if (!updated) throw new Error("TASK_NOT_FOUND");
    await browser.storage.local.set({ [TASK_STORAGE_KEY]: next });
    activePowerShellQueueTask = null;
    if (powershellComposerStatus) {
      powershellComposerStatus.textContent = groupId
        ? "已确认结果未知；整个任务组已隔离，历史保留且不会重放，正在加载其他任务组…"
        : "已确认结果未知；当前任务已从待执行队列隔离，历史保留且不会重放…";
    }
    await load();
  } catch (error) {
    if (powershellComposerStatus) powershellComposerStatus.textContent =
      "未知结果确认未能保存；队列保持暂停 · " + (error?.message || String(error));
    await load();
  }
});

executePowerShellCommandButton?.addEventListener("click", async () => {
  let task = activePowerShellQueueTask;
  const script = powershellCommandDraft?.value || "";
  if (task?.status === "review_approved" && task.execution_intent?.execution_intent_id) {
    executePowerShellCommandButton.disabled = true;
    skipPowerShellCommandButton.disabled = true;
    if (powershellComposerStatus) powershellComposerStatus.textContent =
      "正在查询 Host 已有执行记录；不会重新派发命令…";
    try {
      const response = await browser.runtime.sendMessage(messageContract.request(
        messageContract.TYPES.NATIVE_POWERSHELL_EXECUTION_RESULT_QUERY,
        { task_id: task.task_id }
      ));
      if (!response?.ok) {
        throw new Error(response?.error?.message || response?.error?.code || "执行结果查询失败");
      }
      const status = response.data?.status || "unknown";
      if (["completed", "failed", "timed_out"].includes(status)) {
        activePowerShellQueueTask = null;
        if (powershellComposerStatus) powershellComposerStatus.textContent =
          "Host 已确认执行结果：" + status + "；正在加载下一条命令…";
      } else if (status === "running") {
        if (powershellComposerStatus) powershellComposerStatus.textContent =
          "Host 确认命令仍在执行；不会重复派发，请稍后再次查询";
      } else {
        if (powershellComposerStatus) powershellComposerStatus.textContent =
          "Host 暂无可确认的执行记录；为防止重复执行，当前任务保留在队首";
      }
      await load();
    } catch (error) {
      if (powershellComposerStatus) powershellComposerStatus.textContent =
        "执行结果查询失败；当前任务保留，不会重新执行 · " + (error?.message || String(error));
      await load();
    }
    return;
  }
  const clearScreenCommand = script.trim().toLowerCase();
  if (clearScreenCommand === "cls" || clearScreenCommand === "clear") {
    if (powershellHistoryNode) {
      for (const card of powershellHistoryNode.querySelectorAll('.protocol-task[data-source-kind^="powershell_"][data-task-id]')) {
        if (card.dataset.taskId) hiddenPowerShellHistoryTaskIds.add(card.dataset.taskId);
      }
      // Persist the hidden IDs so closing/reopening the sidebar does not restore cleared rows.
      await browser.storage.local.set({
        [POWERSHELL_HIDDEN_HISTORY_KEY]: [...hiddenPowerShellHistoryTaskIds]
      });
      powershellHistoryNode.replaceChildren();
      const empty = document.createElement("p");
      empty.className = "powershell-empty";
      empty.textContent = "屏幕已清空";
      powershellHistoryNode.append(empty);
    }
    if (powershellCommandCountNode) powershellCommandCountNode.textContent = "0 条命令";
    if (powershellSessionStatusNode) powershellSessionStatusNode.textContent = "屏幕已清空";
    executePowerShellCommandButton.disabled = true;
    skipPowerShellCommandButton.disabled = true;
    try {
      if (task) {
        await sendPowerShellTaskMessage(messageContract.TYPES.TASK_REVIEW, {
          task_id: task.task_id, decision: "skip"
        });
        activePowerShellQueueTask = null;
        if (powershellComposerStatus) powershellComposerStatus.textContent = "已清屏；历史数据仍保留，正在加载下一条命令…";
        await load();
      } else {
        if (powershellCommandDraft) {
          powershellCommandDraft.value = "";
          powershellCommandDraft.disabled = false;
        }
        if (executePowerShellCommandButton) executePowerShellCommandButton.disabled = false;
        if (skipPowerShellCommandButton) skipPowerShellCommandButton.disabled = true;
        if (powershellComposerStatus) powershellComposerStatus.textContent = "已清屏；历史数据仍保留";
      }
    } catch (error) {
      if (powershellComposerStatus) powershellComposerStatus.textContent = "清屏完成，但当前命令未能从队列跳过 · " + (error?.message || String(error));
      await load();
    }
    return;
  }
  if (!script.trim()) {
    if (powershellComposerStatus) powershellComposerStatus.textContent = "命令为空";
    return;
  }
  executePowerShellCommandButton.disabled = true;
  skipPowerShellCommandButton.disabled = true;
  powershellCommandDraft.disabled = true;
  if (!task) {
    // Manual terminal commands become ordinary Host-reviewed tasks in one persistent
    // terminal session. They do not bypass review, execution-intent, or Host checks.
    try {
      const sessionKey = "clea.powershellManualSession";
      const hostCheck = await browser.runtime.sendMessage(
        messageContract.request(messageContract.TYPES.NATIVE_HOST_CHECK)
      );
      if (!hostCheck?.ok || !hostCheck.data?.host_instance_id) {
        throw new Error(hostCheck?.error?.message || "Windows Native Host 未连接");
      }
      const hostInstanceId = hostCheck.data.host_instance_id;
      const sessionStored = await browser.storage.local.get(sessionKey);
      let session = sessionStored[sessionKey];
      const lastCommandAt = Date.parse(session?.last_command_at || "");
      const sessionExpired = !Number.isFinite(lastCommandAt) ||
        Date.now() - lastCommandAt >= 14 * 60 * 1000;
      if (!session || session.host_instance_id !== hostInstanceId || sessionExpired ||
          typeof session.task_group_id !== "string" ||
          !/^clea-ps-group-[A-Za-z0-9._-]{8,120}$/.test(session.task_group_id) ||
          !Number.isInteger(session.next_block_sequence) || session.next_block_sequence < 0) {
        const sessionToken = globalThis.crypto.randomUUID();
        session = {
          task_group_id: "clea-ps-group-manual-" + sessionToken,
          host_instance_id: hostInstanceId,
          next_block_sequence: 0,
          created_at: new Date().toISOString()
        };
      }
      const sequence = session.next_block_sequence;
      const taskId = "clea-manual-" + globalThis.crypto.randomUUID();
      const codeBlockId = "clea-ps-block-manual-" + globalThis.crypto.randomUUID();
      const workingDirectory = workingDirectoryInput?.value?.trim() ||
        DEFAULT_POWERSHELL_WORKING_DIRECTORY;
      const title = script.trim().split(/\r?\n/, 1)[0].slice(0, 120) || "手动 PowerShell 命令";
      task = {
        task_key: taskId, task_id: taskId, title, status: "pending_confirmation",
        source_kind: "powershell_code_block", language: "powershell",
        task_group_id: session.task_group_id, code_block_id: codeBlockId,
        block_sequence: sequence, raw: script, manual_terminal_session: true,
        first_seen_at: new Date().toISOString(), last_seen_at: new Date().toISOString(),
        updated_at: new Date().toISOString(), state_history: [{
          from: null, to: "pending_confirmation", at: new Date().toISOString(),
          details: { source: "manual_terminal" }
        }],
        task: {
          task_type: "command", title, executor: "powershell", action: "run_script",
          parameters: { script, working_directory: workingDirectory },
          confirmation: "required", result_mode: "draft",
          metadata: {
            source_kind: "powershell_code_block", response_id: "manual-terminal",
            block_index: sequence, task_group_id: session.task_group_id,
            code_block_id: codeBlockId, block_sequence: sequence,
            manual_terminal_session: true
          }
        }
      };
      const storedTasks = await browser.storage.local.get(TASK_STORAGE_KEY);
      const tasks = Array.isArray(storedTasks[TASK_STORAGE_KEY]) ? [...storedTasks[TASK_STORAGE_KEY]] : [];
      tasks.push(task);
      session.next_block_sequence = sequence + 1;
      session.last_command_at = new Date().toISOString();
      session.host_instance_id = hostInstanceId;
      await browser.storage.local.set({
        [TASK_STORAGE_KEY]: tasks,
        [sessionKey]: session
      });
      activePowerShellQueueTask = task;
      if (powershellComposerStatus) powershellComposerStatus.textContent = "手动命令已登记；正在提交 Host 审核…";
    } catch (error) {
      if (powershellComposerStatus) powershellComposerStatus.textContent =
        "创建手动命令任务失败 · " + (error?.message || String(error));
      powershellCommandDraft.disabled = false;
      executePowerShellCommandButton.disabled = false;
      return;
    }
  }
  skipPowerShellCommandButton.disabled = true;
  powershellCommandDraft.disabled = true;
  if (powershellComposerStatus) powershellComposerStatus.textContent = "正在保存修改版本并提交审核…";
  try {
    if (task.status === "pending_confirmation") {
      await sendPowerShellTaskMessage(messageContract.TYPES.TASK_SCRIPT_UPDATE, {
        task_id: task.task_id, script
      });
      await sendPowerShellTaskMessage(messageContract.TYPES.TASK_REVIEW, {
        task_id: task.task_id, decision: "approve"
      });
      if (powershellComposerStatus) powershellComposerStatus.textContent =
        "修改版本已保存并通过 Host 审核记录；正在请求执行…";
    } else if (task.status === "review_approved" && !task.execution_intent?.execution_intent_id) {
      if (powershellComposerStatus) powershellComposerStatus.textContent =
        "当前脚本已锁定并通过审核；正在重试执行请求…";
    } else {
      throw new Error("当前命令已提交执行请求或状态不可重试；队列保持暂停");
    }
    const executionResponse = await sendPowerShellTaskMessage(messageContract.TYPES.TASK_EXECUTION_AUTHORIZE, {
      task_id: task.task_id
    });
    const executionResult = executionResponse?.execution_result;
    if (task.manual_terminal_session === true && executionResult?.session_alive === false) {
      await browser.storage.local.set({ "clea.powershellManualSession": null });
    }
    if (!executionResult || typeof executionResult.status !== "string") {
      throw new Error("Host 未返回可确认的执行结果；当前命令保持队首");
    }
    activePowerShellQueueTask = null;
    if (powershellComposerStatus) {
      powershellComposerStatus.textContent = executionResult.status === "completed"
        ? "执行成功；正在加载下一条命令…"
        : ["failed", "timed_out"].includes(executionResult.status)
          ? "执行失败（Host 已确认并记录）；正在加载下一条命令…"
          : "执行结果尚未确认；正在查询 Host 记录，队列不会重放当前命令…";
    }
    await load();
  } catch (error) {
    if (powershellComposerStatus) powershellComposerStatus.textContent =
      "未能完成当前命令 · " + (error?.message || String(error)) + "。队列已暂停，不会自动跳过。";
    console.error("CLEA queued PowerShell execution failed", error);
    await load();
  }
});

skipPowerShellCommandButton?.addEventListener("click", async () => {
  const task = activePowerShellQueueTask;
  if (!task) return;
  skipPowerShellCommandButton.disabled = true;
  executePowerShellCommandButton.disabled = true;
  if (powershellComposerStatus) powershellComposerStatus.textContent = "正在记录“不执行”…";
  try {
    await sendPowerShellTaskMessage(messageContract.TYPES.TASK_REVIEW, {
      task_id: task.task_id, decision: "skip"
    });
    activePowerShellQueueTask = null;
    if (powershellComposerStatus) powershellComposerStatus.textContent = "已记录不执行；正在加载下一条…";
    await load();
  } catch (error) {
    if (powershellComposerStatus) powershellComposerStatus.textContent =
      "未能记录不执行 · " + (error?.message || String(error));
    console.error("CLEA queued PowerShell skip failed", error);
    await load();
  }
});

const clearResponsesButton = document.getElementById("clear-responses");
const clearResponsesStatusNode = document.getElementById("clear-responses-status");
const clearProtocolLogsButton = document.getElementById("clear-protocol-logs");
const clearProtocolLogsStatusNode = document.getElementById("clear-protocol-logs-status");

// 执行用户明确发起的存储清理，并在界面显示确认、成功或失败状态。
async function clearStoredCollection({ button, statusNode, keys, confirmText, successText, failureLabel }) {
  if (!button || !statusNode) return;
  if (!window.confirm(confirmText)) return;
  button.disabled = true;
  statusNode.textContent = "正在清空…";
  try {
    await browser.storage.local.set(Object.fromEntries(keys.map(key => [key, []])));
    statusNode.textContent = successText;
    await load();
  } catch (error) {
    statusNode.textContent = failureLabel + " · " + (error?.message || String(error));
    console.error("CLEA collection clearing failed", error);
  } finally {
    button.disabled = false;
  }
}

clearResponsesButton?.addEventListener("click", () => clearStoredCollection({
  button: clearResponsesButton,
  statusNode: clearResponsesStatusNode,
  keys: [STORAGE_KEY],
  confirmText: "确定清空全部已采集响应数据？此操作不可撤销；不会清空协议任务、协议识别日志或扩展配置。",
  successText: "已清空响应数据；后续页面采集仍可继续。",
  failureLabel: "清空响应数据失败"
}));

clearProtocolLogsButton?.addEventListener("click", () => clearStoredCollection({
  button: clearProtocolLogsButton,
  statusNode: clearProtocolLogsStatusNode,
  keys: [PROTOCOL_DIAGNOSTIC_KEY],
  confirmText: "确定清空全部协议识别运行日志？此操作不可撤销；不会清空响应数据或协议识别结果。",
  successText: "已清空协议识别运行日志。",
  failureLabel: "清空协议识别运行日志失败"
}));

// 初始化各数据分区的折叠/展开行为，不改变其中保存的数据。
function initializeFieldsetToggles() {
  document.querySelectorAll(".fieldset-toggle").forEach(toggle => {
    const panelId = toggle.getAttribute("aria-controls");
    const panel = panelId ? document.getElementById(panelId) : null;
    if (!panel) return;
    const sync = expanded => {
      toggle.setAttribute("aria-expanded", String(expanded));
      panel.hidden = !expanded;
    };
    toggle.addEventListener("click", () => {
      sync(toggle.getAttribute("aria-expanded") !== "true");
    });
    sync(toggle.getAttribute("aria-expanded") !== "false");
  });
}
initializeFieldsetToggles();

const clearProtocolResultsButton = document.getElementById("clear-protocol-results");
const clearProtocolStatusNode = document.getElementById("clear-protocol-status");

// 清除协议结果相关存储；此操作与清空原始响应、生成诊断分开处理。
async function clearProtocolResults() {
  if (!clearProtocolResultsButton || !clearProtocolStatusNode) return;
  const confirmed = window.confirm(
    "确定清空 CLEA 协议识别结果和冲突记录？\n\n将删除本地协议任务及冲突缓存；保留原始对话响应记录、扩展配置和 Windows Native Host 中已登记的数据。此操作不能撤销。"
  );
  if (!confirmed) return;

  clearProtocolResultsButton.disabled = true;
  clearProtocolStatusNode.textContent = "正在清空…";
  try {
    await browser.storage.local.set({
      [TASK_STORAGE_KEY]: [],
      [TASK_CONFLICT_KEY]: [],
      [PROTOCOL_OBSERVATION_KEY]: []
    });
    clearProtocolStatusNode.textContent = "已清空；原始响应记录仍保留。刷新 ChatGPT 页面可重新采集。";
    await load();
  } catch (error) {
    clearProtocolStatusNode.textContent = "清空失败 · " + (error?.message || String(error));
    console.error("CLEA protocol result clearing failed", error);
  } finally {
    clearProtocolResultsButton.disabled = false;
  }
}
clearProtocolResultsButton?.addEventListener("click", clearProtocolResults);
refreshGenerationDiagnosticButton?.addEventListener("click", async () => {
  refreshGenerationDiagnosticButton.disabled = true;
  if (generationDiagnosticNode) generationDiagnosticNode.textContent = "正在读取页面 DOM 证据…";
  try {
    await checkInternalConnections();
  } finally {
    refreshGenerationDiagnosticButton.disabled = false;
  }
});

copyGenerationDiagnosticButton?.addEventListener("click", async () => {
  if (!diagnosticState.generationDiagnostic) return;
  copyGenerationDiagnosticButton.disabled = true;
  if (generationDiagnosticCopyStatusNode) generationDiagnosticCopyStatusNode.textContent = "正在复制…";
  try {
    await copyText(JSON.stringify(diagnosticState.generationDiagnostic, null, 2));
    if (generationDiagnosticCopyStatusNode) generationDiagnosticCopyStatusNode.textContent = "已复制，可直接粘贴到对话中";
  } catch (error) {
    if (generationDiagnosticCopyStatusNode) {
      generationDiagnosticCopyStatusNode.textContent = "复制失败 · " + (error?.message || String(error));
    }
    console.error("CLEA generation diagnostic clipboard copy failed", error);
  } finally {
    copyGenerationDiagnosticButton.disabled = !diagnosticState.generationDiagnostic;
  }
});

// 主动检查 Windows Native Host 连接；连接检查不代表允许执行任务。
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

// 统一取得响应中用于展示的内容块，优先使用已识别的目标块。
function contentItemsOf(record) {
  return Array.isArray(record.target_blocks) && record.target_blocks.length
    ? record.target_blocks
    : (Array.isArray(record.content) ? record.content : []);
}

// 将不同类型的响应内容块转换为便于复制和预览的文本。
function fullContentOf(record) {
  const sections = [];
  for (const item of contentItemsOf(record)) {
    if (item.type === "text" && item.text) sections.push(item.text);
    else if (item.type === "code" && item.text) sections.push(`\n\n${item.language ? "[" + item.language + "]" : "[代码]"}\n${item.text}`);
    else if (item.type === "writing_block" && item.text) sections.push(`\n\n[WritingBlock]\n${item.text}`);
    else if (item.type === "link" && item.url) sections.push(`\n链接：${item.label || item.url}\n${item.url}`);
    else if (item.type === "image") sections.push(`\n[图片] ${item.alt || item.source || "未提供描述"}`);
    else if (item.type === "file") sections.push(`\n[附件] ${item.name || "未命名文件"}${item.url ? "\n" + item.url : ""}${item.mime_type ? "\nMIME： " + item.mime_type : ""}${item.size_bytes != null ? "\n大小： " + item.size_bytes + " bytes" : ""}\n采集状态： ${item.acquisition_status || "metadata_only"}`);
    else if (item.type === "table" && Array.isArray(item.rows)) sections.push("\n[表格]\n" + item.rows.map(row => row.join(" | ")).join("\n"));
  }
  return sections.join("");
}

// 优先使用 Clipboard API；不可用时回退到临时 textarea 复制。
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

// 分开展示已进入任务管理流程的记录和待完成确认观察，后者始终标记为不可执行。
function renderTasks(tasks, observations = []) {
  const powerShellScrollWasAtBottom = powershellHistoryNode
    ? powershellHistoryNode.scrollHeight - powershellHistoryNode.scrollTop - powershellHistoryNode.clientHeight <= 48
    : true;
  if (powershellHistoryNode) powershellHistoryNode.replaceChildren();
  const resultCount = tasks.length + observations.length;
  taskCountNode.textContent = String(resultCount);
  diagnosticState.taskCount = resultCount;
  tasksNode.replaceChildren();
  if (!tasks.length && !observations.length) {
    const empty = document.createElement("p");
    empty.className = "empty";
    empty.textContent = "尚未发现 CLEA 协议响应";
    tasksNode.append(empty);
    if (powershellHistoryNode) {
      const powershellEmpty = document.createElement("p");
      powershellEmpty.className = "powershell-empty";
      powershellEmpty.textContent = "等待 ChatGPT 提供 PowerShell 代码块……";
      powershellHistoryNode.append(powershellEmpty);
    }
    if (powershellCommandCountNode) powershellCommandCountNode.textContent = "0 条命令";
    if (powershellSessionStatusNode) powershellSessionStatusNode.textContent = "等待 PowerShell 任务";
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
    card.dataset.sourceKind = task.source_kind || "";
    card.dataset.taskId = task.task_id || "";
    if (task.source_kind === "powershell_code_block") card.classList.add("powershell-command-entry");
    const isPowerShellEntry = ["powershell_code_block", "powershell_file_attachment"].includes(task.source_kind);
    if (isPowerShellEntry) {
      const commandText = task.source_kind === "powershell_code_block"
        ? (typeof task.task?.parameters?.script === "string" ? task.task.parameters.script : (typeof task.raw === "string" ? task.raw : "脚本内容缺失"))
        : (task.task?.parameters?.script_path || task.source_file?.local_path || task.source_file?.name || "PowerShell 文件");
      const commandDetails = document.createElement("details");
      commandDetails.className = "powershell-command-details";
      commandDetails.open = false;
      const commandSummary = document.createElement("summary");
      const commandPreview = String(commandText).split(/\r?\n/).find(line => line.trim()) || "(空命令)";
      commandSummary.textContent = "> " + commandPreview.trim();
      const commandNode = document.createElement("pre");
      commandNode.className = "result-output";
      commandNode.textContent = String(commandText);
      commandDetails.append(commandSummary, commandNode);
      card.append(commandDetails);

      const executionResult = task.host_execution_result;
      if (executionResult) {
        const resultDetails = document.createElement("details");
        resultDetails.className = "powershell-result-details";
        resultDetails.open = false;
        const resultSummary = document.createElement("summary");
        const outputText = [executionResult.stdout, executionResult.stderr].filter(Boolean).join("\n");
        const displayedOutput = outputText || ("执行状态：" + executionResult.status);
        const outputPreview = displayedOutput.split(/\r?\n/).find(line => line.trim()) || "(无输出)";
        resultSummary.textContent = (executionResult.status === "completed" ? "结果： " : "错误： ") +
          outputPreview.trim() + " · 退出码：" +
          (executionResult.exit_code === null ? "超时" : executionResult.exit_code);
        const outputNode = document.createElement("pre");
        outputNode.className = "task-output" + (executionResult.stderr || executionResult.status !== "completed" ? " task-error" : "");
        outputNode.textContent = displayedOutput;
        resultDetails.append(resultSummary, outputNode);
        card.append(resultDetails);

        const fillResultButton = document.createElement("button");
        fillResultButton.type = "button";
        fillResultButton.className = "action-button powershell-fill-result";
        fillResultButton.textContent = "填入";
        fillResultButton.title = "填入选中的执行结果；未选中时填入完整结果";
        fillResultButton.addEventListener("mousedown", event => event.preventDefault());
        fillResultButton.addEventListener("click", async () => {
          const selection = window.getSelection?.();
          let selectedText = "";
          if (selection && selection.rangeCount > 0 && !selection.isCollapsed) {
            const range = selection.getRangeAt(0);
            const anchor = range.commonAncestorContainer;
            if (anchor === outputNode || outputNode.contains(anchor)) {
              selectedText = selection.toString();
            }
          }
          const draft = selectedText.length ? selectedText : displayedOutput;
          fillResultButton.disabled = true;
          fillResultButton.textContent = "填入中…";
          try {
            const response = await browser.runtime.sendMessage(
              messageContract.request(messageContract.TYPES.COMPOSER_FILL, { draft })
            );
            if (!response?.ok) {
              fillResultButton.textContent = "填入失败";
              const detail = document.createElement("div");
              detail.className = "meta";
              detail.textContent = response?.error?.message ||
                response?.error?.code || "无法填入 ChatGPT 输入框";
              card.append(detail);
              return;
            }
            fillResultButton.textContent = "已填入";
            const detail = document.createElement("div");
            detail.className = "meta";
            detail.textContent = "已追加到 ChatGPT 输入框 · " +
              (selectedText.length ? "选中内容" : "完整执行结果") +
              " · 未发送，请检查后手动发送。";
            card.append(detail);
          } catch (error) {
            fillResultButton.textContent = "填入失败";
            const detail = document.createElement("div");
            detail.className = "meta";
            detail.textContent = error?.message || String(error);
            card.append(detail);
          } finally {
            fillResultButton.disabled = false;
          }
        });
        card.append(fillResultButton);
      }
      tasksNode.append(card);
      return;
    }

    const title = document.createElement("strong");
    title.textContent = task.title || "未命名任务";
    if (task.source_kind === "powershell_code_block") title.classList.add("powershell-command-number");
    const status = document.createElement("span");
    const policyDecision = task.policy_evaluation;
    const statusClass = task.status === "validated" ? "validated"
      : task.status === "review_approved" ? "review-approved"
      : ["pending_policy", "pending_confirmation"].includes(task.status) ? "pending-policy"
      : task.status === "conflict" ? "conflict" : "rejected";
    status.className = "protocol-status " + statusClass;
    status.textContent = task.host_receipt?.status === "received"
      ? (policyDecision?.decision === "deny"
        ? "Windows 已登记（未执行）；本地策略仍拒绝"
        : "Windows 已登记（未执行）")
      : task.status === "validated"
        ? (policyDecision ? "策略处理异常（未执行）" : "协议验证通过（待策略评估）")
        : task.status === "review_approved" && task.source_kind?.startsWith("powershell_")
          ? (task.host_execution_result ? "PowerShell 已执行" : "审核记录已保存 · 待执行")
          : task.status === "rejected" && task.review_decision === "skip"
            ? "队列跳过 · 未执行"
            : task.status === "rejected" && task.review_decision === "reject"
            ? "人工拒绝 · 未执行"
            : task.status === "pending_confirmation" && task.source_kind === "powershell_file_attachment"
              ? "PowerShell 文件候选 · 暂不支持执行"
              : task.status === "pending_confirmation" && task.source_kind === "powershell_code_block"
                ? "PowerShell 候选 · 待选择执行或不执行"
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
      task.source_kind === "powershell_file_attachment"
        ? "来源：ChatGPT .ps1 附件；已保存：" +
          (task.source_file?.local_path || task.task?.parameters?.script_path || "本地路径未读取") +
          "；仅保存候选，不会执行"
        : task.source_kind === "powershell_code_block"
          ? "来源：PowerShell 代码块；仅保存候选，不会执行"
          : (policyDecision?.message || task.error || "等待后续本地策略检查")
    ].join(" · ");
    card.append(title, status, detail);

    // Both PowerShell code blocks and successfully saved .ps1 attachments use the same review controls.
    // Any script/path text is rendered as textContent and is never interpreted as HTML.
    const isPowerShellSource = ["powershell_code_block", "powershell_file_attachment"].includes(task.source_kind);
    if (isPowerShellSource &&
        ["pending_confirmation", "review_approved", "rejected"].includes(task.status)) {
      const provenance = document.createElement("div");
      provenance.className = "meta";
      provenance.textContent = task.source_kind === "powershell_code_block"
        ? [
            "响应：" + (task.response_id || "未知"),
            "代码块：" + (Number.isInteger(task.block_index) ? task.block_index + 1 : "未知"),
            "语言：" + (task.language || "PowerShell")
          ].join(" · ")
        : [
            "来源：已保存的 .ps1 文件附件",
            "文件：" + (task.source_file?.name || "未知文件名"),
            "本地路径：" + (task.source_file?.local_path || task.task?.parameters?.script_path || "路径未读取")
          ].join(" · ");
      card.append(provenance);

      if (task.source_kind === "powershell_code_block") {
        const scriptDetails = document.createElement("details");
        scriptDetails.className = "powershell-script-details";
        scriptDetails.open = false;
        scriptDetails.classList.add("powershell-command-details");
        const commandText = typeof task.task?.parameters?.script === "string"
          ? task.task.parameters.script
          : (typeof task.raw === "string" ? task.raw : "脚本内容缺失");
        const scriptSummary = document.createElement("summary");
        const firstCommandLine = commandText.split(/\r?\n/).find(line => line.trim()) || "(空命令)";
        scriptSummary.textContent = "> " + firstCommandLine.trim();
        const scriptNode = document.createElement("pre");
        scriptNode.className = "result-output";
        scriptNode.textContent = commandText;
        scriptDetails.append(scriptSummary, scriptNode);
        card.append(scriptDetails);

        const copyScript = document.createElement("button");
        copyScript.type = "button";
        copyScript.className = "action-button";
        copyScript.textContent = "复制脚本";
        copyScript.addEventListener("click", async () => {
          copyScript.disabled = true;
          try {
            await copyText(scriptNode.textContent);
            copyScript.textContent = "已复制脚本";
          } catch (error) {
            copyScript.textContent = "复制失败";
            console.error("CLEA PowerShell script copy failed", error);
          } finally {
            copyScript.disabled = false;
          }
        });
        card.append(copyScript);
      }

      const isPendingPowerShell = task.status === "pending_confirmation" &&
        ["powershell_code_block", "powershell_file_attachment"].includes(task.source_kind);
      const isApprovedPowerShell = task.status === "review_approved" &&
        task.source_kind === "powershell_code_block" &&
        task.review_decision === "approve" &&
        task.host_review_receipt?.recorded === true;

      if (isPendingPowerShell || isApprovedPowerShell) {
        const actions = document.createElement("div");
        actions.className = "task-review-actions";
        const executeButton = document.createElement("button");
        executeButton.type = "button";
        executeButton.className = "action-button";
        const executionResult = task.host_execution_result;
        executeButton.textContent = executionResult ? "PowerShell 已执行" : "请在下方命令草稿中执行";
        executeButton.disabled = true;
        const declineButton = document.createElement("button");
        declineButton.type = "button";
        declineButton.className = "action-button";
        declineButton.textContent = "请在下方队列中跳过";
        declineButton.disabled = true;

        const sendTaskReview = async decision => {
          const response = await browser.runtime.sendMessage(
            messageContract.request(messageContract.TYPES.TASK_REVIEW, {
              task_id: task.task_id,
              decision
            })
          );
          if (!response?.ok) {
            throw new Error(response?.error?.message || response?.error?.code || "任务审核决定保存失败");
          }
          return response;
        };

        executeButton.addEventListener("click", async () => {
          executeButton.disabled = true;
          declineButton.disabled = true;
          executeButton.textContent = "正在审核并执行…";
          try {
            if (task.status === "pending_confirmation") {
              if (task.source_kind !== "powershell_code_block") {
                throw new Error("当前仅支持执行 PowerShell 代码块；文件附件暂不支持执行");
              }
              await sendTaskReview("approve");
            }
            const response = await browser.runtime.sendMessage(
              messageContract.request(messageContract.TYPES.TASK_EXECUTION_AUTHORIZE, {
                task_id: task.task_id
              })
            );
            if (!response?.ok) {
              throw new Error(response?.error?.message || response?.error?.code || "Host 未确认执行请求");
            }
            await load();
          } catch (error) {
            executeButton.disabled = false;
            executeButton.textContent = "执行失败（可重试）";
            if (isPendingPowerShell) declineButton.disabled = false;
            console.error("CLEA direct PowerShell execution action failed", error);
            window.alert(error?.message || "PowerShell 执行失败");
            await load();
          }
        });

        declineButton.addEventListener("click", async () => {
          declineButton.disabled = true;
          executeButton.disabled = true;
          declineButton.textContent = "正在记录…";
          try {
            await sendTaskReview("reject");
            await load();
          } catch (error) {
            declineButton.disabled = false;
            executeButton.disabled = false;
            declineButton.textContent = "不执行";
            console.error("CLEA PowerShell decline action failed", error);
            window.alert(error?.message || "未能记录不执行决定");
          }
        });

        if (task.source_kind === "powershell_code_block") {
          const executionNotice = document.createElement("div");
          executionNotice.className = "meta";
          executionNotice.textContent = "请在下方命令队列中编辑并执行；修改版本会单独保存并经过 Host 审核。";
          card.append(executionNotice);
        }
        actions.append(executeButton, declineButton);
        card.append(actions);
        if (isPendingPowerShell && task.source_kind === "powershell_file_attachment") {
          const unsupported = document.createElement("div");
          unsupported.className = "meta";
          unsupported.textContent = "文件附件暂不支持执行；可选择“不执行”";
          card.append(unsupported);
          executeButton.disabled = true;
          executeButton.title = "当前版本暂不支持执行 PowerShell 文件附件";
        }
        if (task.execution_intent?.execution_intent_id) {
          const intentReceipt = document.createElement("div");
          intentReceipt.className = "meta";
          intentReceipt.textContent = "Host 执行意图回执 · " +
            task.execution_intent.execution_intent_id +
            " · 开发临时许可；非正式可信授权";
          card.append(intentReceipt);
        }
        if (executionResult) {
          const executionNode = document.createElement("div");
          executionNode.className = "meta";
          executionNode.textContent = "PowerShell 执行结果 · " + executionResult.status +
            " · 退出码：" + (executionResult.exit_code === null ? "无（超时）" : executionResult.exit_code) +
            " · 耗时：" + executionResult.duration_ms + " ms";
          card.append(executionNode);
          if (executionResult.stdout || executionResult.stderr) {
            const outputDetails = document.createElement("details");
            outputDetails.className = "powershell-result-details";
            outputDetails.open = false;
            const outputSummary = document.createElement("summary");
            const outputPreview = (executionResult.stdout || executionResult.stderr || "")
              .split(/\r?\n/).find(line => line.trim()) || "(无输出)";
            outputSummary.textContent = executionResult.status === "completed"
              ? "结果： " + outputPreview.trim()
              : "错误： " + outputPreview.trim();
            const outputNode = document.createElement("pre");
            outputNode.className = "task-output" + (executionResult.stderr ? " task-error" : "");
            outputNode.textContent = [executionResult.stdout, executionResult.stderr].filter(Boolean).join("\\n");
            outputDetails.append(outputSummary, outputNode);
            card.append(outputDetails);
          }
        }
      }
    }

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

  // Existing task cards (including their review/execute handlers) are moved, not cloned,
  // into the terminal. This preserves event handlers and the established Host authorization path.
  const powerShellCards = [...tasksNode.querySelectorAll('.protocol-task[data-source-kind^="powershell_"]')];
  if (powershellHistoryNode) {
    const visiblePowerShellCards = powerShellCards.filter(card => !hiddenPowerShellHistoryTaskIds.has(card.dataset.taskId));
    for (const card of visiblePowerShellCards.reverse()) powershellHistoryNode.append(card);
    if (!visiblePowerShellCards.length) {
      const empty = document.createElement("p");
      empty.className = "powershell-empty";
      empty.textContent = "等待 ChatGPT 提供 PowerShell 代码块……";
      powershellHistoryNode.append(empty);
    }
    if (powershellCommandCountNode) {
      powershellCommandCountNode.textContent = visiblePowerShellCards.length + " 条命令";
    }
    if (powershellSessionStatusNode) {
      powershellSessionStatusNode.textContent = visiblePowerShellCards.length
        ? "已加载任务 · 每个代码块独立审核"
        : (hiddenPowerShellHistoryTaskIds.size ? "屏幕已清空" : "等待 PowerShell 任务");
    }
    if (powerShellScrollWasAtBottom) powershellHistoryNode.scrollTop = powershellHistoryNode.scrollHeight;
  }
  if (!tasksNode.querySelector(".protocol-task")) {
    const empty = document.createElement("p");
    empty.className = "empty";
    empty.textContent = "暂无其他协议任务";
    tasksNode.append(empty);
  }

  renderPowerShellQueue(tasks);
  const target = tasks.find(task => task.task_id === TARGET_DIAGNOSTIC_TASK_ID);
  diagnosticState.targetFound = Boolean(target);
  diagnosticState.targetStatus = target?.status || "无记录";
  diagnosticState.targetHostStatus = target?.host_status?.found
    ? target.host_status.status
    : target?.host_receipt?.status
      ? "回执：" + target.host_receipt.status
      : "无回执";
  diagnosticState.renderedCards = tasksNode.querySelectorAll(".protocol-task").length + powerShellCards.length;
  renderDiagnostics();
}

// 按时间倒序展示每次协议解析的 outcome、code、原因和响应关联信息。
function renderProtocolLogs(logs) {
  diagnosticState.protocolLogs = Array.isArray(logs) ? [...logs] : [];
  refreshGenerationDiagnosticExport();
  if (!protocolLogsNode) return;
  const entries = [...diagnosticState.protocolLogs].reverse();
  if (protocolLogCountNode) protocolLogCountNode.textContent = String(entries.length);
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

// 展示采集到的原始响应观察及其内容摘要、完成状态和协议诊断摘要。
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
    title.textContent = (record.role || "unknown") + " · " + (record.status || "captured") +
      " · " + (record.completion_status || "完成状态未知");
    const body = fullContentOf(record);
    const preview = document.createElement("div");
    preview.className = "preview";
    preview.textContent = body || "（无可提取文本）";
    const actions = document.createElement("div");
    actions.className = "record-actions";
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
    actions.append(copy);
    const meta = document.createElement("div");
    meta.className = "meta";
    meta.textContent = new Date(record.captured_at).toLocaleString() +
      " · " + contentItemsOf(record).length + " 个目标数据块 · " + [...body].length + " 字" +
      (record.protocol_diagnostic
        ? " · 协议：" + record.protocol_diagnostic.code + "（" + record.protocol_diagnostic.reason + "）"
        : " · 协议：尚无诊断记录");
    article.append(title, preview, actions, meta);
    recordsNode.append(article);
  });
}

// 首次打开或刷新时集中读取存储，再分别更新响应、协议日志、任务和诊断区域。
// 按 response_id 展示后台链路节点的输入输出摘要。
function renderResponseFlowDiagnostics(events) {
  if (!responseFlowNode) return;
  const rows = Array.isArray(events) ? events : [];
  responseFlowNode.replaceChildren();
  if (!rows.length) {
    const empty = document.createElement("p");
    empty.className = "empty";
    empty.textContent = "尚无响应处理链路数据";
    responseFlowNode.append(empty);
    return;
  }
  const grouped = new Map();
  for (const event of rows) {
    const list = grouped.get(event.response_id) || [];
    list.push(event);
    grouped.set(event.response_id, list);
  }
  for (const [responseId, items] of [...grouped.entries()].reverse()) {
    const card = document.createElement("article");
    card.className = "protocol-log";
    const heading = document.createElement("strong");
    heading.textContent = responseId;
    const tools = document.createElement("div");
    tools.className = "data-tools";
    const copyButton = document.createElement("button");
    copyButton.type = "button";
    copyButton.textContent = "复制本组数据（" + items.length + " 条）";
    copyButton.addEventListener("click", async () => {
      copyButton.disabled = true;
      try {
        await copyText(JSON.stringify(items, null, 2));
        copyButton.textContent = "已复制本组数据";
      } catch (error) {
        copyButton.textContent = "复制失败";
        console.error("CLEA response flow diagnostic copy failed", error);
      } finally {
        window.setTimeout(() => {
          copyButton.textContent = "复制本组数据（" + items.length + " 条）";
          copyButton.disabled = false;
        }, 1800);
      }
    });
    tools.append(copyButton);
    card.append(heading, tools);
    for (const event of items) {
      const line = document.createElement("div");
      line.className = "meta";
      line.textContent = event.node + " · " + JSON.stringify(event.output || {});
      card.append(line);
    }
    responseFlowNode.append(card);
  }
}

clearResponseFlowDiagnosticsButton?.addEventListener("click", async () => {
  if (!window.confirm("确定清空全部响应处理链路诊断数据吗？此操作不会清空原始响应数据或协议识别结果。")) return;
  clearResponseFlowDiagnosticsButton.disabled = true;
  if (responseFlowDiagnosticsStatusNode) {
    responseFlowDiagnosticsStatusNode.textContent = "正在清空…";
  }
  try {
    await browser.storage.local.set({ [RESPONSE_FLOW_DIAGNOSTIC_KEY]: [] });
    renderResponseFlowDiagnostics([]);
    if (responseFlowDiagnosticsStatusNode) {
      responseFlowDiagnosticsStatusNode.textContent = "链路诊断数据已清空；其他数据未受影响";
    }
  } catch (error) {
    if (responseFlowDiagnosticsStatusNode) {
      responseFlowDiagnosticsStatusNode.textContent = "清空失败 · " + (error?.message || String(error));
    }
    console.error("CLEA response flow diagnostic clear failed", error);
  } finally {
    clearResponseFlowDiagnosticsButton.disabled = false;
  }
});

async function load() {
  diagnosticState.loadStatus = "正在读取…";
  diagnosticState.error = "";
  renderDiagnostics();
  try {
    const stored = await browser.storage.local.get([
      STORAGE_KEY, TASK_STORAGE_KEY, TASK_CONFLICT_KEY, PROTOCOL_DIAGNOSTIC_KEY,
      PROTOCOL_OBSERVATION_KEY, GENERATION_DIAGNOSTIC_KEY, RESPONSE_FLOW_DIAGNOSTIC_KEY,
      POWERSHELL_HIDDEN_HISTORY_KEY, HOST_SESSION_STORAGE_KEY
    ]);
    renderHostSessionState(stored[HOST_SESSION_STORAGE_KEY]);
    hiddenPowerShellHistoryTaskIds.clear();
    for (const taskId of Array.isArray(stored[POWERSHELL_HIDDEN_HISTORY_KEY])
      ? stored[POWERSHELL_HIDDEN_HISTORY_KEY] : []) {
      if (typeof taskId === "string" && taskId) hiddenPowerShellHistoryTaskIds.add(taskId);
    }
    renderRecords(Array.isArray(stored[STORAGE_KEY]) ? stored[STORAGE_KEY] : []);
    renderResponseFlowDiagnostics(stored[RESPONSE_FLOW_DIAGNOSTIC_KEY] || []);
    diagnosticState.generationDiagnosticEvents = stored[GENERATION_DIAGNOSTIC_KEY] || null;
    renderProtocolLogs(stored[PROTOCOL_DIAGNOSTIC_KEY] || []);
    const tasks = Array.isArray(stored[TASK_STORAGE_KEY]) ? stored[TASK_STORAGE_KEY] : [];
    const conflicts = Array.isArray(stored[TASK_CONFLICT_KEY]) ? stored[TASK_CONFLICT_KEY] : [];
    const observations = Array.isArray(stored[PROTOCOL_OBSERVATION_KEY])
      ? stored[PROTOCOL_OBSERVATION_KEY] : [];
    diagnosticState.loadStatus = "成功";
    renderTasks([...tasks, ...conflicts], observations);
    renderDiagnostics();
    // A lost Native Messaging reply must be reconciled from the Host's durable
    // attempt record before the queue can advance or the command can be retried.
    void recoverPowerShellExecutionResults(tasks);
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

// 监听本地存储变化，让后台新写入的响应和协议结果即时反映到侧边栏。
browser.storage.onChanged.addListener((changes, area) => {
  if (area !== "local") return;
  if (changes[HOST_SESSION_STORAGE_KEY]) renderHostSessionState(changes[HOST_SESSION_STORAGE_KEY].newValue);
  if (changes[STORAGE_KEY]) renderRecords(changes[STORAGE_KEY].newValue || []);
  if (changes[PROTOCOL_DIAGNOSTIC_KEY]) renderProtocolLogs(changes[PROTOCOL_DIAGNOSTIC_KEY].newValue || []);
  if (changes[RESPONSE_FLOW_DIAGNOSTIC_KEY]) renderResponseFlowDiagnostics(changes[RESPONSE_FLOW_DIAGNOSTIC_KEY].newValue || []);
  if (changes[GENERATION_DIAGNOSTIC_KEY]) {
    diagnosticState.generationDiagnosticEvents = changes[GENERATION_DIAGNOSTIC_KEY].newValue || null;
    refreshGenerationDiagnosticExport();
  }
  if (changes[POWERSHELL_HIDDEN_HISTORY_KEY]) {
    hiddenPowerShellHistoryTaskIds.clear();
    for (const taskId of Array.isArray(changes[POWERSHELL_HIDDEN_HISTORY_KEY].newValue)
      ? changes[POWERSHELL_HIDDEN_HISTORY_KEY].newValue : []) {
      if (typeof taskId === "string" && taskId) hiddenPowerShellHistoryTaskIds.add(taskId);
    }
    browser.storage.local.get([TASK_STORAGE_KEY, TASK_CONFLICT_KEY, PROTOCOL_OBSERVATION_KEY])
      .then(stored => renderTasks([
        ...(stored[TASK_STORAGE_KEY] || []),
        ...(stored[TASK_CONFLICT_KEY] || [])
      ], stored[PROTOCOL_OBSERVATION_KEY] || []));
  }
  if (changes[TASK_STORAGE_KEY] || changes[TASK_CONFLICT_KEY] || changes[PROTOCOL_OBSERVATION_KEY]) {
    browser.storage.local.get([TASK_STORAGE_KEY, TASK_CONFLICT_KEY, PROTOCOL_OBSERVATION_KEY])
      .then(stored => renderTasks([
        ...(stored[TASK_STORAGE_KEY] || []),
        ...(stored[TASK_CONFLICT_KEY] || [])
      ], stored[PROTOCOL_OBSERVATION_KEY] || []));
  }
});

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

    // Reuse the same background composer-fill route as the existing “填入” button.
    // It targets the active ChatGPT tab and appends without replacing existing input.
    const response = await browser.runtime.sendMessage(messageContract.request(
      messageContract.TYPES.COMPOSER_FILL, { draft, tab_id: tab.id }
    ));
    if (!response?.ok) {
      const code = response?.error?.code || "DRAFT_INSERT_FAILED";
      if (code === "COMPOSER_NOT_EMPTY") {
        throw new Error("ChatGPT 输入框已有内容，未覆盖原文");
      }
      if (code === "CONTENT_RECEIVER_UNAVAILABLE") {
        throw new Error("ChatGPT 页面接收端不可用，请刷新页面后重试");
      }
      throw new Error(response?.error?.message || `草稿未能写入输入框（${code}）；未发送消息`);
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
checkInternalConnections();
