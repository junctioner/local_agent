// 后台脚本：校验消息来源、串行化存储更新，并隔离观察记录与可进入策略流程的任务候选。
const STORAGE_KEY = "clea.responses";
const TASK_STORAGE_KEY = "clea.protocolTasks";
const TASK_CONFLICT_KEY = "clea.protocolTaskConflicts";
const PROTOCOL_OBSERVATION_KEY = "clea.protocolObservations";
const PROTOCOL_DIAGNOSTIC_KEY = "clea.protocolDiagnostics";
const GENERATION_DIAGNOSTIC_KEY = "clea.generationDiagnostics";
const RESPONSE_FLOW_DIAGNOSTIC_KEY = "clea.responseFlowDiagnostics";
const HOST_SESSION_STORAGE_KEY = "clea.hostSessionState";
let writeQueue = Promise.resolve();

// Publish Native Host lifecycle changes to extension storage so the sidebar can
// render the same global session snapshot without opening another Native Host port.
globalThis.CLEA_NATIVE_MESSAGING.onHostSessionChanged(event => {
  const snapshot = globalThis.CLEA_NATIVE_MESSAGING.getHostSessionState();
  browser.storage.local.set({
    [HOST_SESSION_STORAGE_KEY]: {
      ...snapshot,
      event_type: event?.type || "host_session_changed",
      event_at: new Date().toISOString()
    }
  }).catch(error => console.error("CLEA Host session state persistence failed", error));
});

const contract = globalThis.CLEA_MESSAGE_CONTRACT;

// 仅允许来自本扩展自身页面（例如侧边栏）的请求访问扩展页面专用接口。
function isExtensionPageSender(sender) {
  const extensionBaseUrl = browser.runtime.getURL("");
  return Boolean(
    sender &&
    sender.id === browser.runtime.id &&
    !sender.tab &&
    typeof sender.url === "string" &&
    sender.url.startsWith(extensionBaseUrl)
  );
}

// Task review shares the same serialized storage queue as all other background writes.
globalThis.CLEA_HANDLE_TASK_REVIEW = globalThis.CLEA_CREATE_TASK_REVIEW_HANDLER({
  browser,
  contract,
  transition: globalThis.CLEA_TASK_TRANSITION,
  isExtensionPageSender,
  getWriteQueue: () => writeQueue,
  setWriteQueue: queue => { writeQueue = queue; },
  nativeMessaging: globalThis.CLEA_NATIVE_MESSAGING,
  extensionBuild: browser.runtime.getManifest().version
});

globalThis.CLEA_HANDLE_TASK_EXECUTION_AUTHORIZATION =
  globalThis.CLEA_CREATE_TASK_EXECUTION_AUTHORIZATION_HANDLER({
    browser,
    contract,
    transition: globalThis.CLEA_TASK_TRANSITION,
    isExtensionPageSender,
    getWriteQueue: () => writeQueue,
    setWriteQueue: queue => { writeQueue = queue; },
    nativeMessaging: globalThis.CLEA_NATIVE_MESSAGING,
    extensionBuild: browser.runtime.getManifest().version
  });

// 仅接受扩展注入到受支持 ChatGPT HTTPS 页面中的 content script 消息.
function isChatGPTContentSender(sender) {
  const pageUrl = sender?.url || sender?.tab?.url || "";
  if (sender?.id !== browser.runtime.id ||
      !sender?.tab || typeof sender.tab.id !== "number") return false;
  try {
    const url = new URL(pageUrl);
    return url.protocol === "https:" &&
      (url.hostname === "chatgpt.com" || url.hostname === "chat.openai.com");
  } catch {
    return false;
  }
}

// 对当前活动标签页执行握手，确认它是 ChatGPT 页面且 content script 正常响应。
async function pingActiveChatGPTTab(request) {
  let tabs;
  try {
    tabs = await browser.tabs.query({ active: true, lastFocusedWindow: true });
  } catch (error) {
    return contract.failure(request, "TAB_QUERY_FAILED", error?.message || "无法查询当前标签页");
  }

  const tab = tabs.find(item => Number.isInteger(item.id) && (() => {
    try {
      const url = new URL(item.url || "");
      return url.protocol === "https:" &&
        (url.hostname === "chatgpt.com" || url.hostname === "chat.openai.com");
    } catch {
      return false;
    }
  })());
  if (!tab) {
    const activeTab = tabs.find(item => Number.isInteger(item.id));
    return contract.failure(
      request,
      "ACTIVE_TAB_NOT_CHATGPT",
      "最近聚焦的浏览器窗口当前活动标签页不是受支持的 ChatGPT 页面。",
      { selected_tab_url: activeTab?.url || null }
    );
  }

  const contentRequest = contract.request(contract.TYPES.CONTENT_PING);
  try {
    const response = await browser.tabs.sendMessage(tab.id, contentRequest);
    if (!response?.ok || response?.data?.ready !== true) {
      return contract.failure(request, "CONTENT_HANDSHAKE_INVALID", "页面接收端返回了无效握手响应");
    }
    return contract.success(request, {
      connected: true,
      tab_id: tab.id,
      content: response.data
    });
  } catch (error) {
    return contract.failure(
      request,
      "CONTENT_RECEIVER_UNAVAILABLE",
      "当前标签页没有可用的 CLEA 页面接收端。请确认标签页是 ChatGPT 页面，并刷新页面后重试。",
      { tab_id: tab.id, selected_tab_url: tab.url || null, cause: error?.message || "tabs.sendMessage failed" }
    );
  }
}

// 统一消息入口：先验证消息契约，再按消息类型和发送方权限分流。
browser.runtime.onMessage.addListener((message, sender) => {
  if (!contract?.isRequest(message)) return undefined;

  // 响应采集入口：只允许 ChatGPT content script 上报，并将存储操作放入串行队列。
  if (message.type === contract.TYPES.RESPONSE_UPSERT) {
    if (!isChatGPTContentSender(sender)) {
      return Promise.resolve(contract.failure(message, "UNTRUSTED_RESPONSE_SOURCE",
        "响应采集消息必须来自受支持的 ChatGPT 页面 content script"));
    }
    const record = message.payload?.record;
    if (!record || !record.response_id ||
        !["user", "assistant", "system", "unknown"].includes(record.role)) {
      return Promise.resolve(contract.failure(message, "RESPONSE_RECORD_INVALID",
        "响应记录缺少有效 response_id 或 role"));
    }

    const operation = writeQueue.then(async () => {
      // 本段只做解析、诊断和候选登记；不会调用 Native Host 或任何任务执行器。
      // Parsing and task bookkeeping remain capture-only: no Native Host or executor calls.
      // 解析器缺失时显式记录 unavailable，不能把解析失败误判为通过。
      // 记录进入解析器前的内容结构摘要；不输出响应正文。
      console.info("[CLEA][Trace][background:before-parse]", {
        response_id: record.response_id,
        status: record.status,
        completion_status: record.completion_status,
        content_count: Array.isArray(record.content) ? record.content.length : null,
        segments: Array.isArray(record.content) ? record.content.map((item, index) => ({
          index, type: item?.type,
          text_length: typeof item?.text === "string" ? item.text.length : null,
          starts_with_json: typeof item?.text === "string" ? item.text.trimStart().startsWith("{") : false
        })) : []
      });
      // 只根据响应中的实际内容格式识别 PowerShell 代码块；不再调用 JSON 协议解析器。
      const workingDirectorySettings = await browser.storage.local.get("clea.powershellWorkingDirectory");
      const configuredWorkingDirectory = workingDirectorySettings["clea.powershellWorkingDirectory"];
      const powershellRecognition = globalThis.CLEA_EXTRACT_POWERSHELL_CANDIDATES?.(record, {
        working_directory: typeof configuredWorkingDirectory === "string" && configuredWorkingDirectory.trim()
          ? configuredWorkingDirectory.trim() : "D:\\workspace.git\\local_agent"
      }) || {
        candidates: [], code: "RECOGNIZER_UNAVAILABLE"
      };
      const codeCandidates = Array.isArray(powershellRecognition.candidates)
        ? powershellRecognition.candidates : [];
      // .ps1 文件必须先由 downloads API 保存完成；只有确认本地文件存在后才产生任务候选。
      const ps1Acquisition = await globalThis.CLEA_ACQUIRE_PS1_ATTACHMENT_CANDIDATES?.(record) || {
        candidates: [], results: [], code: "PS1_ACQUIRER_UNAVAILABLE"
      };
      const fileCandidates = Array.isArray(ps1Acquisition.candidates)
        ? ps1Acquisition.candidates : [];
      const powershellCandidates = [...codeCandidates, ...fileCandidates];
      const diagnostic = {
        outcome: powershellCandidates.length ? "pending_confirmation" : "not_recognized",
        code: powershellCandidates.length ? "POWERSHELL_CANDIDATE_PENDING_REVIEW" : powershellRecognition.code,
        reason: powershellCandidates.length
          ? "识别到 PowerShell 候选；仅待人工审核，不会执行。"
          : "当前响应未识别到受支持的 PowerShell 代码块。"
      };
      // 为每条响应生成轻量诊断摘要，便于按 response_id 追踪每次解析结果。
      console.info("[CLEA][Trace][background:parse-result]", {
        response_id: record.response_id,
        outcome: diagnostic.outcome,
        code: diagnostic.code,
        reason: diagnostic.reason
      });
      // N04-N09：记录同一响应在后台识别链路中的数据形态；只诊断，不改变业务判断。
      // 接收计数独立持久化，避免 500 条链路事件滚动后丢失累计次数。
      const RECEIVE_DIAGNOSTIC_KEY = "clea.responseReceiveDiagnostics";
      const stored = await browser.storage.local.get([
        STORAGE_KEY, PROTOCOL_DIAGNOSTIC_KEY, PROTOCOL_OBSERVATION_KEY,
        RESPONSE_FLOW_DIAGNOSTIC_KEY, RECEIVE_DIAGNOSTIC_KEY
      ]);
      const receiveDiagnostics = Array.isArray(stored[RECEIVE_DIAGNOSTIC_KEY])
        ? stored[RECEIVE_DIAGNOSTIC_KEY] : [];
      const previousReceive = receiveDiagnostics.find(item => item.response_id === record.response_id) || null;
      const receivedAt = new Date().toISOString();
      const receiveDiagnostic = globalThis.CLEA_TRACK_RESPONSE_RECEIVE?.(
        previousReceive, record.response_id, receivedAt
      ) || {
        response_id: record.response_id,
        receive_count: (previousReceive?.receive_count || 0) + 1,
        first_received_at: previousReceive?.first_received_at || receivedAt,
        last_received_at: receivedAt,
        duplicate_detected: Boolean(previousReceive),
        duplicate_reason: previousReceive ? "SAME_RESPONSE_ID_RECEIVED_AGAIN" : null
      };
      const receiveIndex = receiveDiagnostics.findIndex(item => item.response_id === record.response_id);
      if (receiveIndex >= 0) receiveDiagnostics[receiveIndex] = receiveDiagnostic;
      else receiveDiagnostics.push(receiveDiagnostic);
      receiveDiagnostics.splice(0, Math.max(0, receiveDiagnostics.length - 500));
      console.info("[CLEA][Trace][background:receive-count]", receiveDiagnostic);
      const flowEvents = [];
      const flowPush = (node, input, output) => flowEvents.push({
        response_id: record.response_id, node, at: new Date().toISOString(), input, output
      });
      const segments = Array.isArray(record.content) ? record.content : [];
      const codeSegments = segments.filter(item => item?.type === "code" && typeof item.text === "string");
      flowPush("N04_BACKGROUND_RECEIVE",
        { role: record.role, content_count: segments.length },
        {
          accepted: true,
          response_id: record.response_id,
          receive_count: receiveDiagnostic.receive_count,
          first_received_at: receiveDiagnostic.first_received_at,
          last_received_at: receiveDiagnostic.last_received_at,
          duplicate_detected: receiveDiagnostic.duplicate_detected,
          duplicate_reason: receiveDiagnostic.duplicate_reason
        });
      flowPush("N05_RESPONSE_FORMAT",
        { segment_types: segments.map(item => item?.type || "unknown") },
        { has_code: codeSegments.length > 0, has_text: segments.some(item => item?.type === "text") });
      flowPush("N06_CODE_BLOCK_EXTRACTION",
        { code_segment_count: codeSegments.length },
        { extracted_count: codeSegments.length,
          blocks: codeSegments.map((item, index) => ({ index, language: item.language || null, text_length: item.text.length })) });
      flowPush("N06A_PS1_ATTACHMENT_ACQUISITION",
        {
          ps1_attachment_count: ps1Acquisition.results.length,
          attachment_discovery: record.attachment_discovery || null
        },
        {
          results: ps1Acquisition.results.map(item => ({
            name: item.name || null, status: item.status, code: item.code || null,
            reused: Boolean(item.reused), download_id: item.download_id || null,
            local_path: item.local_path || null
          })),
          discovery_summary: record.attachment_discovery ? {
            anchor_count: record.attachment_discovery.anchor_count,
            explicit_file_marker_count: record.attachment_discovery.explicit_file_marker_count,
            download_anchor_count: record.attachment_discovery.download_anchor_count,
            sandbox_anchor_count: record.attachment_discovery.sandbox_anchor_count,
            ordinary_http_link_count: record.attachment_discovery.ordinary_http_link_count,
            filename_text_only_count: record.attachment_discovery.filename_text_only_count,
            code_block_filename_reference_count: record.attachment_discovery.code_block_filename_reference_count
          } : null,
          saved_candidate_count: fileCandidates.length
        });
      const powershellBlocks = codeSegments.filter(item => ["powershell", "pwsh", "ps1"].includes(String(item.language || "").toLowerCase()));
      flowPush("N07_LANGUAGE_DETECTION",
        { code_block_count: codeSegments.length },
        { powershell_block_count: powershellBlocks.length, languages: codeSegments.map(item => item.language || null) });
      const powershellCommands = powershellBlocks.flatMap((item, blockIndex) =>
        item.text.split(/\r?\n/).map(line => line.trim()).filter(line =>
          /^(Get-[A-Za-z][A-Za-z0-9-]*|Set-[A-Za-z][A-Za-z0-9-]*|New-[A-Za-z][A-Za-z0-9-]*|Remove-[A-Za-z][A-Za-z0-9-]*|Select-Object|Where-Object|Format-List|Format-Table|\$[A-Za-z_][A-Za-z0-9_]*\s*=)/i.test(line)
        ).map(command => ({ block_index: blockIndex, command: command.slice(0, 500) }))
      );
      flowPush("N08_POWERSHELL_COMMAND_EXTRACTION",
        { powershell_block_count: powershellBlocks.length },
        { command_count: powershellCommands.length, commands: powershellCommands });
      flowPush("N09_RECOGNITION_RESULT",
        { recognition_outcome: diagnostic.outcome, recognition_code: diagnostic.code,
          powershell_recognition_code: powershellRecognition.code || null },
        { powershell_command_detected: powershellCommands.length > 0,
          powershell_candidate_count: powershellCandidates.length,
          code_block_candidate_count: codeCandidates.length,
          saved_file_candidate_count: fileCandidates.length,
          task_candidate_created: powershellCandidates.length > 0,
          candidate_status: powershellCandidates.length ? "pending_confirmation" : null });
      const diagnosticRecord = {
        response_id: record.response_id,
        role: record.role,
        status: record.status || null,
        completion_status: record.completion_status || null,
        outcome: diagnostic.outcome,
        code: diagnostic.code,
        reason: diagnostic.reason,
        task_id: powershellCandidates[0]?.task_id || null,
        title: powershellCandidates[0]?.title || null,
        checked_at: new Date().toISOString()
      };
      const records = Array.isArray(stored[STORAGE_KEY]) ? stored[STORAGE_KEY] : [];
      const index = records.findIndex(item => item.response_id === record.response_id);
      const enrichedRecord = {
        ...record,
        protocol_diagnostic: diagnosticRecord,
        ps1_attachment_acquisition: ps1Acquisition.results
      };
      if (index >= 0) records[index] = { ...records[index], ...enrichedRecord };
      else records.push(enrichedRecord);
      records.sort((a, b) =>
        String(a.captured_at || "").localeCompare(String(b.captured_at || "")));
      const diagnostics = Array.isArray(stored[PROTOCOL_DIAGNOSTIC_KEY])
        ? stored[PROTOCOL_DIAGNOSTIC_KEY] : [];
      const diagnosticIndex = diagnostics.findIndex(item => item.response_id === record.response_id);
      if (diagnosticIndex >= 0) diagnostics[diagnosticIndex] = diagnosticRecord;
      else diagnostics.push(diagnosticRecord);
      // 待确认观察与正式任务分开保存；它们不会进入任务候选或执行链路。
      const observations = Array.isArray(stored[PROTOCOL_OBSERVATION_KEY])
        ? stored[PROTOCOL_OBSERVATION_KEY] : [];
      if (diagnostic.outcome === "pending_confirmation" && diagnostic.observation) {
        const observation = {
          response_id: record.response_id,
          role: record.role,
          completion_status: record.completion_status || "unconfirmed",
          outcome: diagnostic.outcome,
          code: diagnostic.code,
          reason: diagnostic.reason,
          task_id: diagnostic.observation.task_id,
          title: diagnostic.observation.title,
          checked_at: diagnosticRecord.checked_at
        };
        const observationIndex = observations.findIndex(item => item.response_id === record.response_id);
        if (observationIndex >= 0) observations[observationIndex] = observation;
        else observations.push(observation);
      } else {
        const observationIndex = observations.findIndex(item => item.response_id === record.response_id);
        if (observationIndex >= 0) observations.splice(observationIndex, 1);
      }
      await browser.storage.local.set({
        [STORAGE_KEY]: records,
        [PROTOCOL_DIAGNOSTIC_KEY]: diagnostics,
        [PROTOCOL_OBSERVATION_KEY]: observations,
        [RECEIVE_DIAGNOSTIC_KEY]: receiveDiagnostics,
        [RESPONSE_FLOW_DIAGNOSTIC_KEY]: [
          ...(Array.isArray(stored[RESPONSE_FLOW_DIAGNOSTIC_KEY]) ? stored[RESPONSE_FLOW_DIAGNOSTIC_KEY] : []),
          ...flowEvents
        ].slice(-500)
      });
      // 代码块和已保存附件只以 pending_confirmation 候选进入任务管理器；
      // 不把它们提升为 validated，也不进入策略授权或执行链路。
      const candidates = powershellCandidates;
      const taskStore = await browser.storage.local.get([TASK_STORAGE_KEY, TASK_CONFLICT_KEY]);
      const result = globalThis.CLEA_TASK_UPSERT_CANDIDATES?.(
        taskStore[TASK_STORAGE_KEY] || [],
        taskStore[TASK_CONFLICT_KEY] || [],
        candidates,
        record
      );
      if (result) {
        if (typeof globalThis.CLEA_POLICY_APPLY_TO_TASKS !== "function") {
          throw new Error("CLEA policy task bridge unavailable; refusing to persist unreviewed validated tasks");
        }
        const policyTasks = globalThis.CLEA_POLICY_APPLY_TO_TASKS(result.tasks);
        await browser.storage.local.set({
          [TASK_STORAGE_KEY]: policyTasks,
          [TASK_CONFLICT_KEY]: result.conflicts
        });
        const queueStore = await browser.storage.local.get("clea.powershellCommandQueue");
        const commandQueue = Array.isArray(queueStore["clea.powershellCommandQueue"])
          ? [...queueStore["clea.powershellCommandQueue"]] : [];
        const knownQueueIds = new Set(commandQueue.map(item => item.task_id));
        for (const candidate of policyTasks) {
          if (candidate.source_kind !== "powershell_code_block" || knownQueueIds.has(candidate.task_id)) continue;
          const capturedScript = candidate.task?.parameters?.script || candidate.raw || "";
          commandQueue.push({
            task_id: candidate.task_id,
            captured_script: capturedScript,
            captured_at: candidate.created_at || candidate.captured_at || new Date().toISOString(),
            queue_order: commandQueue.length,
            status: candidate.status || "pending_confirmation"
          });
          knownQueueIds.add(candidate.task_id);
        }
        await browser.storage.local.set({ "clea.powershellCommandQueue": commandQueue });
      }
    });

    // 单次写入失败不污染后续队列；当前请求仍会收到失败回执。
    // Keep the queue usable after an individual write fails, while returning that failure to its sender.
    writeQueue = operation.catch(error => {
      console.error("CLEA response/task storage failed", error);
    });
    return operation
      .then(() => contract.success(message, { stored: true, response_id: record.response_id }))
      .catch(error => contract.failure(message, "RESPONSE_STORE_FAILED",
        error?.message || "响应记录保存失败"));
  }

  // 生成状态快照只接受观察型事件，并拒绝混入完成状态、响应正文等越权字段。
  if (message.type === contract.TYPES.DIAGNOSTIC_SNAPSHOT_UPSERT) {
    if (!isChatGPTContentSender(sender)) {
      return Promise.resolve(contract.failure(message, "UNTRUSTED_DIAGNOSTIC_SOURCE",
        "诊断快照必须来自受支持的 ChatGPT 页面 content script"));
    }
    const snapshot = message.payload?.snapshot;
    const events = Array.isArray(snapshot?.events) ? snapshot.events : null;
    const validEvents = events && events.length <= 200 && events.every(event =>
      event && event.schema_version === 1 &&
      typeof event.session_id === "string" &&
      typeof event.event_id === "string" &&
      typeof event.event_kind === "string" &&
      typeof event.source === "string" &&
      event.scope && typeof event.scope === "object" &&
      event.signal_assessment === "observation" &&
      !Object.prototype.hasOwnProperty.call(event, "completion_status") &&
      !Object.prototype.hasOwnProperty.call(event, "completion_evidence") &&
      !Object.prototype.hasOwnProperty.call(event, "response_text") &&
      !Object.prototype.hasOwnProperty.call(event, "text"));
    if (snapshot?.diagnostic_version !== 2 || !validEvents ||
        JSON.stringify(snapshot).length > 1048576) {
      return Promise.resolve(contract.failure(message, "DIAGNOSTIC_SNAPSHOT_INVALID",
        "诊断快照结构无效或超出大小限制"));
    }

    const operation = writeQueue.then(() =>
      browser.storage.local.set({ [GENERATION_DIAGNOSTIC_KEY]: snapshot })
    );
    writeQueue = operation.catch(error => {
      console.error("CLEA generation diagnostic storage failed", error);
    });
    return operation
      .then(() => contract.success(message, {
        stored: true,
        session_id: snapshot.session_id,
        event_count: events.length
      }))
      .catch(error => contract.failure(message, "DIAGNOSTIC_STORE_FAILED",
        error?.message || "诊断快照保存失败"));
  }

  // 下面的 Native Host、任务查询和草稿操作仅对扩展页面开放，不接受网页脚本直接调用。
  if (!isExtensionPageSender(sender)) {
    return Promise.resolve(contract.failure(message, "UNTRUSTED_EXTENSION_MESSAGE",
      "该消息只允许由 CLEA 扩展页面发起"));
  }

  // Persist the user's edited PowerShell draft before the normal Host review/authorization path.
  if (message.type === contract.TYPES.TASK_SCRIPT_UPDATE) {
    const taskId = message.payload?.task_id;
    const script = message.payload?.script;
    if (typeof taskId !== "string" || !/^[A-Za-z0-9._-]{8,128}$/.test(taskId) ||
        typeof script !== "string" || !script.trim() || script.length > 64 * 1024) {
      return Promise.resolve(contract.failure(message, "TASK_SCRIPT_UPDATE_INVALID",
        "任务 ID 或 PowerShell 草稿无效（脚本上限 64 KB）"));
    }
    const operation = writeQueue.then(async () => {
      const stored = await browser.storage.local.get(TASK_STORAGE_KEY);
      const tasks = Array.isArray(stored[TASK_STORAGE_KEY]) ? [...stored[TASK_STORAGE_KEY]] : [];
      const index = tasks.findIndex(item => item.task_id === taskId);
      if (index < 0) return { error: { code: "TASK_NOT_FOUND", message: "未找到待执行命令" } };
      const task = tasks[index];
      if (task.status !== "pending_confirmation" ||
          task.source_kind !== "powershell_code_block" ||
          task.task?.executor !== "powershell" || task.task?.action !== "run_script") {
        return { error: { code: "TASK_NOT_EDITABLE", message: "命令已审核或状态不允许修改；未更改原任务" } };
      }
      const original = task.original_script ?? task.task?.parameters?.script ?? task.raw;
      tasks[index] = {
        ...task,
        original_script: original,
        raw: script,
        task: {
          ...task.task,
          parameters: { ...task.task.parameters, script }
        },
        script_revision: (Number.isInteger(task.script_revision) ? task.script_revision : 0) + 1,
        script_edited_at: new Date().toISOString(),
        script_edited: script !== original
      };
      await browser.storage.local.set({ [TASK_STORAGE_KEY]: tasks });
      return { task: tasks[index] };
    });
    writeQueue = operation.catch(error => console.error("CLEA PowerShell draft update failed", error));
    return operation.then(result => result.error
      ? contract.failure(message, result.error.code, result.error.message)
      : contract.success(message, {
          task_id: result.task.task_id,
          script_revision: result.task.script_revision,
          script_edited: result.task.script_edited,
          persisted: true
        })
    ).catch(error => contract.failure(message, "TASK_SCRIPT_UPDATE_FAILED",
      error?.message || "保存修改后的 PowerShell 命令失败"));
  }

  // Manual review records a human decision only; execution remains a separate, disabled capability.
  if (message.type === contract.TYPES.TASK_REVIEW) {
    return globalThis.CLEA_HANDLE_TASK_REVIEW?.(message, sender) ||
      Promise.resolve(contract.failure(message, "TASK_REVIEW_UNAVAILABLE",
        "人工审核处理器未加载；未修改任务状态"));
  }

  // A second, explicit user action authorizes a PowerShell code-block task.
  // This records authorization only; no Native Host request or process is started here.
  if (message.type === contract.TYPES.TASK_EXECUTION_AUTHORIZE) {
    return globalThis.CLEA_HANDLE_TASK_EXECUTION_AUTHORIZATION?.(message, sender) ||
      Promise.resolve(contract.failure(message, "TASK_EXECUTION_AUTHORIZATION_UNAVAILABLE",
        "执行授权处理器未加载；任务状态未改变"));
  }

  if (message.type === contract.TYPES.NATIVE_HOST_CHECK) {
    if (typeof globalThis.CLEA_NATIVE_MESSAGING?.check !== "function") {
      return Promise.resolve(contract.failure(message, "NATIVE_CLIENT_UNAVAILABLE", "Native Messaging 客户端未加载"));
    }
    return globalThis.CLEA_NATIVE_MESSAGING.check(browser.runtime, browser.runtime.getManifest().version)
      .then(result => result.connected
        ? contract.success(message, result)
        : contract.failure(message, "NATIVE_HOST_UNAVAILABLE", result.error || "Native Host 连接失败", { stage: result.stage || null }));
  }

  // 登记前再次检查本地策略状态；即使登记成功，也明确保持执行关闭。
  if (message.type === contract.TYPES.NATIVE_TASK_SUBMIT) {
    const taskId = message.payload?.task_id;
    if (typeof taskId !== "string" || !/^[A-Za-z0-9._-]{8,128}$/.test(taskId)) {
      return Promise.resolve(contract.failure(message, "TASK_ID_INVALID", "任务 ID 无效"));
    }
    if (typeof globalThis.CLEA_NATIVE_MESSAGING?.submitTask !== "function") {
      return Promise.resolve(contract.failure(message, "NATIVE_CLIENT_UNAVAILABLE", "Native Messaging 任务客户端未加载"));
    }
    return browser.storage.local.get(TASK_STORAGE_KEY).then(async stored => {
      const tasks = Array.isArray(stored[TASK_STORAGE_KEY]) ? stored[TASK_STORAGE_KEY] : [];
      const task = tasks.find(item => item.task_id === taskId && item.task);
      if (!task || !task.task ||
          !["pending_policy", "rejected"].includes(task.status) ||
          !task.policy_evaluation ||
          !["allow_candidate", "deny"].includes(task.policy_evaluation.decision) ||
          task.policy_evaluation.execution_allowed !== false ||
          task.policy_evaluation.requires_confirmation !== true) {
        return contract.failure(message, "TASK_NOT_ELIGIBLE", "任务缺少有效协议内容或本地策略记录，拒绝发送");
      }
      const result = await globalThis.CLEA_NATIVE_MESSAGING.submitTask(
        browser.runtime, browser.runtime.getManifest().version, task.task
      );
      const updateOperation = writeQueue.then(async () => {
        const latest = await browser.storage.local.get(TASK_STORAGE_KEY);
        const current = Array.isArray(latest[TASK_STORAGE_KEY]) ? latest[TASK_STORAGE_KEY] : [];
        const index = current.findIndex(item => item.task_id === taskId);
        if (index < 0) return;
        current[index] = result.accepted
          ? { ...current[index], host_receipt: result.receipt, host_received_at: new Date().toISOString(), host_submission_error: null }
          : { ...current[index], host_submission_error: { message: result.error || "Native Host submission failed", stage: result.stage || null, at: new Date().toISOString() } };
        await browser.storage.local.set({ [TASK_STORAGE_KEY]: current });
      });
      writeQueue = updateOperation.catch(error => console.error("CLEA task receipt storage failed", error));
      try { await updateOperation; } catch (error) {
        return contract.failure(message, "TASK_RECEIPT_STORE_FAILED", error?.message || "无法保存 Host 回执");
      }
      return result.accepted
        ? contract.success(message, result.receipt)
        : contract.failure(message, "NATIVE_TASK_SUBMIT_FAILED", result.error || "Native Host 拒绝接收", { stage: result.stage || null });
    }).catch(error => contract.failure(message, "TASK_LOOKUP_FAILED", error?.message || "读取任务失败"));
  }

  // 只查询已经取得 Host 登记回执的任务，并把查询快照写回扩展存储。
  if (message.type === contract.TYPES.NATIVE_TASK_QUERY) {
    const taskId = message.payload?.task_id;
    if (typeof taskId !== "string" || !/^[A-Za-z0-9._-]{8,128}$/.test(taskId)) {
      return Promise.resolve(contract.failure(message, "TASK_ID_INVALID", "任务 ID 无效"));
    }
    if (typeof globalThis.CLEA_NATIVE_MESSAGING?.queryTask !== "function") {
      return Promise.resolve(contract.failure(message, "NATIVE_CLIENT_UNAVAILABLE", "Native Messaging 查询客户端未加载"));
    }
    return browser.storage.local.get(TASK_STORAGE_KEY).then(async stored => {
      const tasks = Array.isArray(stored[TASK_STORAGE_KEY]) ? stored[TASK_STORAGE_KEY] : [];
      const task = tasks.find(item => item.task_id === taskId && item.task && item.host_receipt?.status === "received");
      if (!task) {
        return contract.failure(message, "TASK_NOT_REGISTERED", "任务尚无 Windows 首次登记回执，拒绝查询");
      }
      const result = await globalThis.CLEA_NATIVE_MESSAGING.queryTask(
        browser.runtime, browser.runtime.getManifest().version, taskId
      );
      if (result.error) {
        return contract.failure(message, "NATIVE_TASK_QUERY_FAILED", result.error, { stage: result.stage || null });
      }
      const updateOperation = writeQueue.then(async () => {
        const latest = await browser.storage.local.get(TASK_STORAGE_KEY);
        const current = Array.isArray(latest[TASK_STORAGE_KEY]) ? latest[TASK_STORAGE_KEY] : [];
        const index = current.findIndex(item => item.task_id === taskId);
        if (index < 0) return;
        current[index] = {
          ...current[index],
          host_status: result.found ? result.task : { found: false, task_id: taskId, execution_enabled: false },
          host_status_queried_at: new Date().toISOString()
        };
        await browser.storage.local.set({ [TASK_STORAGE_KEY]: current });
      });
      writeQueue = updateOperation.catch(error => console.error("CLEA task status storage failed", error));
      try { await updateOperation; } catch (error) {
        return contract.failure(message, "TASK_STATUS_STORE_FAILED", error?.message || "无法保存 Host 状态");
      }
      return contract.success(message, {
        found: result.found,
        task: result.task || null,
        execution_enabled: false
      });
    }).catch(error => contract.failure(message, "TASK_LOOKUP_FAILED", error?.message || "读取任务失败"));
  }

  // Recover a PowerShell execution outcome from the Host's durable attempt record.
  // A missing or unknown outcome is never replayed automatically.
  if (message.type === contract.TYPES.NATIVE_POWERSHELL_EXECUTION_RESULT_QUERY) {
    const taskId = message.payload?.task_id;
    if (typeof taskId !== "string" || !/^[A-Za-z0-9._-]{8,128}$/.test(taskId)) {
      return Promise.resolve(contract.failure(message, "TASK_ID_INVALID", "任务 ID 无效"));
    }
    if (typeof globalThis.CLEA_NATIVE_MESSAGING?.queryPowerShellExecutionResult !== "function") {
      return Promise.resolve(contract.failure(message, "NATIVE_CLIENT_UNAVAILABLE",
        "PowerShell 执行结果恢复客户端未加载"));
    }
    return browser.storage.local.get(TASK_STORAGE_KEY).then(async stored => {
      const tasks = Array.isArray(stored[TASK_STORAGE_KEY]) ? stored[TASK_STORAGE_KEY] : [];
      const task = tasks.find(item => item.task_id === taskId);
      const intent = task?.execution_intent;
      if (!task || task.source_kind !== "powershell_code_block" ||
          task.status !== "review_approved" ||
          typeof intent?.execution_intent_id !== "string" ||
          !task.host_review_receipt?.authorization_record_id) {
        return contract.failure(message, "TASK_NOT_RECOVERABLE",
          "任务没有可恢复的 Host 执行意图");
      }
      const queried = await globalThis.CLEA_NATIVE_MESSAGING.queryPowerShellExecutionResult(
        browser.runtime, browser.runtime.getManifest().version, taskId
      );
      if (queried.error) {
        return contract.failure(message, "NATIVE_POWERSHELL_RESULT_QUERY_FAILED",
          queried.error, { stage: queried.stage || null });
      }
      if (queried.found) {
        const result = queried.result;
        if (result.execution_intent_id !== intent.execution_intent_id ||
            result.request_revision !== intent.request_revision ||
            result.task_digest !== intent.task_digest ||
            result.script_sha256 !== intent.script_sha256 ||
            result.review_authorization_record_id !== task.host_review_receipt.authorization_record_id) {
          return contract.failure(message, "POWERSHELL_EXECUTION_RESULT_RECEIPT_MISMATCH",
            "Host 执行结果与本地审核/执行回执不匹配，拒绝同步");
        }
      }
      const queriedAt = new Date().toISOString();
      const updateOperation = writeQueue.then(async () => {
        const latest = await browser.storage.local.get(TASK_STORAGE_KEY);
        const current = Array.isArray(latest[TASK_STORAGE_KEY]) ? [...latest[TASK_STORAGE_KEY]] : [];
        const index = current.findIndex(item => item.task_id === taskId);
        if (index < 0) throw new Error("TASK_NOT_FOUND");
        const latestTask = current[index];
        if (latestTask.execution_intent?.execution_intent_id !== intent.execution_intent_id) {
          throw new Error("EXECUTION_INTENT_CHANGED_DURING_RESULT_RECOVERY");
        }
        // A query can race the original execution reply. Never let an older
        // running/not-found snapshot overwrite a terminal result already saved.
        if (["completed", "failed", "timed_out"].includes(
          latestTask.host_execution_result?.status
        )) return;
        current[index] = {
          ...latestTask,
          execution_result_recovery: {
            status: queried.found ? queried.result.status : "not_found",
            queried_at: queriedAt,
            error: null
          },
          ...(queried.found ? {
            host_execution_result: queried.result,
            execution_outcome: queried.result.status === "completed" ? "succeeded"
              : ["failed", "timed_out"].includes(queried.result.status) ? "failed"
              : queried.result.status
          } : {})
        };
        await browser.storage.local.set({ [TASK_STORAGE_KEY]: current });
      });
      writeQueue = updateOperation.catch(error =>
        console.error("CLEA PowerShell execution result recovery storage failed", error));
      try {
        await updateOperation;
      } catch (error) {
        return contract.failure(message, "POWERSHELL_EXECUTION_RESULT_RECOVERY_STORE_FAILED",
          error?.message || "无法保存 Host 执行结果恢复记录");
      }
      if (queried.found && ["completed", "failed", "timed_out"].includes(queried.result.status) &&
          task.task_group_id && task.manual_terminal_session !== true) {
        const groupBlocks = tasks.filter(item => item.task_group_id === task.task_group_id);
        const finalSequence = groupBlocks.reduce((max, item) =>
          Number.isInteger(item.block_sequence) ? Math.max(max, item.block_sequence) : max, -1);
        if (task.block_sequence === finalSequence &&
            typeof globalThis.CLEA_NATIVE_MESSAGING.closePowerShellGroupSession === "function") {
          try {
            await globalThis.CLEA_NATIVE_MESSAGING.closePowerShellGroupSession(
              browser.runtime, browser.runtime.getManifest().version,
              task.task_group_id, "task_group_completed"
            );
          } catch (error) {
            console.warn("CLEA recovered PowerShell task-group cleanup failed", error);
          }
        }
      }
      return contract.success(message, {
        task_id: taskId,
        found: queried.found,
        status: queried.found ? queried.result.status : "not_found",
        execution_verified: queried.found ? queried.result.execution_verified : false,
        execution_enabled: false
      });
    }).catch(error => contract.failure(message, "POWERSHELL_EXECUTION_RESULT_RECOVERY_FAILED",
      error?.message || "PowerShell 执行结果恢复失败"));
  }

  // 只读取已登记任务的结果快照；结果不会因此被视为已验证执行。
  if (message.type === contract.TYPES.NATIVE_TASK_RESULT_QUERY) {
    const taskId = message.payload?.task_id;
    if (typeof taskId !== "string" || !/^[A-Za-z0-9._-]{8,128}$/.test(taskId)) {
      return Promise.resolve(contract.failure(message, "TASK_ID_INVALID", "任务 ID 无效"));
    }
    if (typeof globalThis.CLEA_NATIVE_MESSAGING?.queryTaskResult !== "function") {
      return Promise.resolve(contract.failure(message, "NATIVE_CLIENT_UNAVAILABLE", "Native Messaging 结果查询客户端未加载"));
    }
    return browser.storage.local.get(TASK_STORAGE_KEY).then(async stored => {
      const tasks = Array.isArray(stored[TASK_STORAGE_KEY]) ? stored[TASK_STORAGE_KEY] : [];
      const task = tasks.find(item => item.task_id === taskId && item.task && item.host_receipt?.status === "received");
      if (!task) {
        return contract.failure(message, "TASK_NOT_REGISTERED", "任务尚无 Windows 登记回执，拒绝查询结果");
      }
      const result = await globalThis.CLEA_NATIVE_MESSAGING.queryTaskResult(
        browser.runtime, browser.runtime.getManifest().version, taskId
      );
      if (result.error) {
        return contract.failure(message, "NATIVE_TASK_RESULT_QUERY_FAILED", result.error, { stage: result.stage || null });
      }
      const updateOperation = writeQueue.then(async () => {
        const latest = await browser.storage.local.get(TASK_STORAGE_KEY);
        const current = Array.isArray(latest[TASK_STORAGE_KEY]) ? latest[TASK_STORAGE_KEY] : [];
        const index = current.findIndex(item => item.task_id === taskId);
        if (index < 0) return;
        current[index] = {
          ...current[index],
          host_result: result.found ? {
            found: true, task_id: taskId, result: result.result,
            result_sha256: result.result_sha256, recorded_at: result.recorded_at,
            execution_verified: false, execution_enabled: false
          } : { found: false, task_id: taskId, execution_verified: false, execution_enabled: false },
          host_result_queried_at: new Date().toISOString()
        };
        await browser.storage.local.set({ [TASK_STORAGE_KEY]: current });
      });
      writeQueue = updateOperation.catch(error => console.error("CLEA task result storage failed", error));
      try { await updateOperation; } catch (error) {
        return contract.failure(message, "TASK_RESULT_STORE_FAILED", error?.message || "无法保存 Host 结果快照");
      }
      return contract.success(message, {
        found: result.found, task_id: taskId, result: result.result || null,
        execution_verified: false, execution_enabled: false
      });
    }).catch(error => contract.failure(message, "TASK_LOOKUP_FAILED", error?.message || "读取任务失败"));
  }

  // 将 PowerShell 输出文本追加到当前 ChatGPT 输入框；不写入任务存储、不自动发送。
  if (message.type === contract.TYPES.COMPOSER_FILL) {
    const draft = message.payload?.draft;
    if (typeof draft !== "string" || !draft.trim() || draft.length > 48000) {
      return Promise.resolve(contract.failure(message, "DRAFT_INVALID", "填入内容为空或超出长度限制"));
    }
    return (async () => {
      let tab = null;
      const requestedTabId = message.payload?.tab_id;
      if (Number.isInteger(requestedTabId)) {
        try { tab = await browser.tabs.get(requestedTabId); }
        catch (error) {
          return contract.failure(message, "TARGET_TAB_UNAVAILABLE",
            "生成草稿时对应的 ChatGPT 标签页已不可用，请重试。",
            { cause: error?.message || "tabs.get failed" });
        }
        try {
          const url = new URL(tab.url || "");
          if (url.protocol !== "https:" ||
              !["chatgpt.com", "chat.openai.com"].includes(url.hostname)) tab = null;
        } catch { tab = null; }
        if (!tab) return contract.failure(message, "TARGET_TAB_NOT_CHATGPT",
          "目标标签页不是受支持的 ChatGPT 页面，请切换到 ChatGPT 对话后重试。");
      } else {
        let tabs;
        try { tabs = await browser.tabs.query({ active: true, lastFocusedWindow: true }); }
        catch (error) { return contract.failure(message, "TAB_QUERY_FAILED", error?.message || "无法查询当前标签页"); }
        tab = tabs.find(item => Number.isInteger(item.id) && (() => {
          try {
            const url = new URL(item.url || "");
            return url.protocol === "https:" &&
              (url.hostname === "chatgpt.com" || url.hostname === "chat.openai.com");
          } catch { return false; }
        })());
      }
      if (!tab) return contract.failure(message, "ACTIVE_TAB_NOT_CHATGPT", "请先切换到目标 ChatGPT 对话页面");
      try {
        const append = message.payload?.append !== false;
        const submit = message.payload?.submit === true;
        const response = await browser.tabs.sendMessage(tab.id,
          contract.request(contract.TYPES.CONTENT_DRAFT_INSERT, { draft, append, submit }));
        if (!response?.ok) return contract.failure(message,
          response?.error?.code || "DRAFT_INSERT_FAILED",
          response?.error?.message || "未能将内容填入 ChatGPT 输入框");
        if (submit && response.data?.sent !== true) {
          return contract.failure(message, "COMPOSER_SUBMIT_NOT_CONFIRMED",
            "文本已填入，但页面未确认提交");
        }
        return contract.success(message, {
          inserted: true, appended: Boolean(response.data?.appended), sent: response.data?.sent === true,
          character_count: response.data?.character_count || draft.length
        });
      } catch (error) {
        return contract.failure(message, "CONTENT_RECEIVER_UNAVAILABLE",
          "ChatGPT 页面接收端不可用；请刷新 ChatGPT 页面后重试。",
          { cause: error?.message || "tabs.sendMessage failed" });
      }
    })();
  }

  // 将可用结果整理为草稿并写入 ChatGPT 空输入框；不自动发送、不执行任务。
  if (message.type === contract.TYPES.DRAFT_PREPARE) {
    const taskId = message.payload?.task_id;
    if (typeof taskId !== "string" || !/^[A-Za-z0-9._-]{8,128}$/.test(taskId)) {
      return Promise.resolve(contract.failure(message, "TASK_ID_INVALID", "任务 ID 无效"));
    }
    if (typeof globalThis.CLEA_BUILD_RESULT_DRAFT !== "function") {
      return Promise.resolve(contract.failure(message, "DRAFT_BUILDER_UNAVAILABLE", "结果草稿构建模块未加载"));
    }
    return browser.storage.local.get(TASK_STORAGE_KEY).then(async stored => {
      const tasks = Array.isArray(stored[TASK_STORAGE_KEY]) ? stored[TASK_STORAGE_KEY] : [];
      const task = tasks.find(item => item.task_id === taskId &&
        item.host_receipt?.status === "received" &&
        item.host_result?.found === true &&
        item.host_result?.execution_verified === false &&
        item.host_result?.execution_enabled === false);
      if (!task) return contract.failure(message, "RESULT_NOT_AVAILABLE", "任务没有可用且未验证的 Windows 结果快照");
      const draft = globalThis.CLEA_BUILD_RESULT_DRAFT(task);
      if (typeof draft !== "string" || !draft || draft.length > 48000) {
        return contract.failure(message, "DRAFT_BUILD_FAILED", "结果草稿无效或超出长度限制");
      }
      let tabs;
      try { tabs = await browser.tabs.query({ active: true, lastFocusedWindow: true }); }
      catch (error) { return contract.failure(message, "TAB_QUERY_FAILED", error?.message || "无法查询当前标签页"); }
      const tab = tabs.find(item => Number.isInteger(item.id) && (() => {
        try { const url = new URL(item.url || ""); return url.protocol === "https:" && (url.hostname === "chatgpt.com" || url.hostname === "chat.openai.com"); }
        catch { return false; }
      })());
      if (!tab) return contract.failure(message, "ACTIVE_TAB_NOT_CHATGPT", "请先切换到目标 ChatGPT 对话页面");
      try {
        const response = await browser.tabs.sendMessage(tab.id,
          contract.request(contract.TYPES.CONTENT_DRAFT_INSERT, { draft }));
        if (!response?.ok) return contract.failure(message, response?.error?.code || "DRAFT_INSERT_FAILED",
          response?.error?.message || "页面未能安全插入草稿");
        return contract.success(message, { inserted: true, sent: false, task_id: taskId,
          character_count: response.data?.character_count || draft.length, execution_verified: false });
      } catch (error) {
        return contract.failure(message, "CONTENT_RECEIVER_UNAVAILABLE",
          "ChatGPT 页面接收端不可用；请刷新 ChatGPT 页面后重试。",
          { cause: error?.message || "tabs.sendMessage failed" });
      }
    }).catch(error => contract.failure(message, "DRAFT_PREPARE_FAILED", error?.message || "准备结果草稿失败"));
  }

  // 返回后台脚本和消息契约版本，用于侧边栏内部连接诊断。
  if (message.type === contract.TYPES.BACKGROUND_PING) {
    return Promise.resolve(contract.success(message, {
      connected: true,
      component: "background",
      message_contract_version: contract.VERSION
    }));
  }

  // 将活动标签页握手请求交给专用检查函数。
  if (message.type === contract.TYPES.ACTIVE_TAB_PING) {
    return pingActiveChatGPTTab(message);
  }

  return Promise.resolve(contract.failure(message, "MESSAGE_TYPE_NOT_ALLOWED",
    "消息类型不在后台通信白名单中"));
});
