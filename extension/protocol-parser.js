// 协议解析器：只负责识别和结构校验，不负责执行任务，也不授予本地执行权限。
(() => {
  const MAX_RESPONSE_LENGTH = 64 * 1024;
  const MAX_TASK_BYTES = 64 * 1024;
  const MAX_DEPTH = 16;
  const MAX_NODES = 10000;
  const MAX_ARRAY_ITEMS = 256;
  const MAX_STRING_BYTES = 8 * 1024;
  const REQUIRED_TASK = ["protocol", "version", "task_id", "task_type", "title", "executor", "action", "parameters"];
  const ALLOWED_TASK = new Set([...REQUIRED_TASK, "description", "confirmation", "result_mode", "timeout_seconds", "depends_on", "metadata"]);
  const TASK_TYPES = new Set(["command", "file", "code", "git", "data", "workflow", "python"]);
  const EXECUTORS = new Set(["powershell", "git", "python", "file", "data", "workflow"]);
  const ENVELOPE_KEYS = ["protocol", "version", "message_type", "task"];

  // 按 UTF-8 字节计算长度，避免多字节字符绕过协议大小限制。
  function utf8Length(value) {
    try { return new TextEncoder().encode(value).length; }
    catch (_error) { return Infinity; }
  }
  // 按 Unicode 字符计算标题等字段长度，避免直接使用 UTF-16 code unit 数量。
  function characterLength(value) { return [...value].length; }

  // 限制 JSON 的深度、节点数、数组长度和字符串大小，防止异常复杂数据消耗资源。
  function validateJsonTree(root) {
    let nodes = 0;
    // 递归检查每个节点；任一资源限制超出即拒绝整个 JSON 树。
    function visit(value, depth) {
      nodes++;
      if (nodes > MAX_NODES || depth > MAX_DEPTH) return false;
      if (value === null || typeof value === "boolean") return true;
      if (typeof value === "number") return Number.isFinite(value);
      if (typeof value === "string") return utf8Length(value) <= MAX_STRING_BYTES;
      if (Array.isArray(value)) {
        return value.length <= MAX_ARRAY_ITEMS && value.every(item => visit(item, depth + 1));
      }
      if (value && typeof value === "object") {
        return Object.entries(value).every(([key, child]) =>
          utf8Length(key) <= MAX_STRING_BYTES && visit(child, depth + 1));
      }
      return false;
    }
    return visit(root, 0);
  }

  // 校验任务字段白名单、必需字段、类型和值域；未知字段一律不接受。
  function validateTask(task) {
    if (!task || typeof task !== "object" || Array.isArray(task)) return "任务必须是 JSON 对象";
    const unknown = Object.keys(task).filter(key => !ALLOWED_TASK.has(key));
    if (unknown.length) return "任务存在未知字段：" + unknown.join(", ");
    for (const key of REQUIRED_TASK) {
      if (!Object.prototype.hasOwnProperty.call(task, key)) return "任务缺少必需字段：" + key;
    }
    if (task.protocol !== "CLEA") return "task.protocol 必须为 CLEA";
    if (task.version !== "1.0") return "不支持的 Task Protocol 版本";
    if (typeof task.task_id !== "string" || !/^[A-Za-z0-9._-]{8,128}$/.test(task.task_id)) return "task_id 格式无效";
    if (!TASK_TYPES.has(task.task_type)) return "未知 task_type";
    if (typeof task.title !== "string" || !task.title.trim() || characterLength(task.title) > 160) return "title 必须为 1-160 字符";
    if (typeof task.executor !== "string" || !EXECUTORS.has(task.executor)) return "未知 executor";
    if (typeof task.action !== "string" || !task.action.trim() || characterLength(task.action) > 80) return "action 必须为 1-80 字符";
    if (!task.parameters || typeof task.parameters !== "object" || Array.isArray(task.parameters)) return "parameters 必须为对象";
    if (task.description !== undefined && (typeof task.description !== "string" || characterLength(task.description) > 2000)) return "description 格式无效";
    if (task.confirmation !== undefined && !["required", "recommended", "none"].includes(task.confirmation)) return "confirmation 格式无效";
    if (task.result_mode !== undefined && task.result_mode !== "draft") return "result_mode 只能为 draft";
    if (task.timeout_seconds !== undefined && (!Number.isInteger(task.timeout_seconds) || task.timeout_seconds < 1 || task.timeout_seconds > 600)) return "timeout_seconds 必须为 1-600 的整数";
    if (task.depends_on !== undefined && (!Array.isArray(task.depends_on) || task.depends_on.length > 100 || !task.depends_on.every(x => typeof x === "string" && characterLength(x) <= 128) || new Set(task.depends_on).size !== task.depends_on.length)) return "depends_on 格式无效";
    if (task.metadata !== undefined && (!task.metadata || typeof task.metadata !== "object" || Array.isArray(task.metadata))) return "metadata 必须为对象";
    if (!validateJsonTree(task)) return "任务 JSON 复杂度、字符串或数值超出限制";
    if (utf8Length(JSON.stringify(task)) > MAX_TASK_BYTES) return "任务超过 64 KiB 限制";
    if (task.task_type === "git" && task.executor !== "git") return "git task_type 必须使用 git executor";
    if (task.task_type === "python" && task.executor !== "python") return "python task_type 必须使用 python executor";
    return null;
  }

  // 在 JSON.parse 前遍历原始文本，确保重复对象键不会被解析器静默覆盖。
  // Walk JSON structure before JSON.parse so duplicate object keys are rejected.
  function hasDuplicateKeys(source) {
    let i = 0;
    // 跳过 JSON 允许的空白字符，供下面的轻量语法遍历器使用。
    const whitespace = () => { while (/\s/.test(source[i] || "") && i < source.length) i++; };
    // 读取一个 JSON 字符串 token，并利用 JSON.parse 正确处理转义字符。
    function stringToken() {
      const start = i++;
      while (i < source.length) {
        if (source[i] === "\\") { i += 2; continue; }
        if (source[i++] === '"') break;
      }
      return JSON.parse(source.slice(start, i));
    }
    // 递归遍历对象、数组和标量；发现重复键或语法结构错误时立即停止。
    function value() {
      whitespace();
      if (source[i] === "{") {
        i++;
        whitespace();
        const keys = new Set();
        if (source[i] === "}") { i++; return false; }
        while (i < source.length) {
          whitespace();
          if (source[i] !== '"') throw new Error("JSON 对象键无效");
          const key = stringToken();
          if (keys.has(key)) return true;
          keys.add(key);
          whitespace();
          if (source[i++] !== ":") throw new Error("JSON 对象缺少冒号");
          if (value()) return true;
          whitespace();
          if (source[i] === "}") { i++; return false; }
          if (source[i++] !== ",") throw new Error("JSON 对象分隔符无效");
        }
        throw new Error("JSON 对象未闭合");
      }
      if (source[i] === "[") {
        i++;
        whitespace();
        if (source[i] === "]") { i++; return false; }
        while (i < source.length) {
          if (value()) return true;
          whitespace();
          if (source[i] === "]") { i++; return false; }
          if (source[i++] !== ",") throw new Error("JSON 数组分隔符无效");
        }
        throw new Error("JSON 数组未闭合");
      }
      if (source[i] === '"') { stringToken(); return false; }
      const start = i;
      while (i < source.length && !/[\s,}\]]/.test(source[i])) i++;
      if (start === i) throw new Error("JSON 值无效");
      return false;
    }
    const duplicate = value();
    whitespace();
    if (i !== source.length) throw new Error("JSON 存在尾随内容");
    return duplicate;
  }

  // 完成证据必须绑定当前响应 ID 和内容哈希，且包含有效规则、信号与确认时间。
  function hasConfirmedCompletionEvidence(record) {
    const evidence = record?.completion_evidence;
    return record?.completion_status === "confirmed" &&
      typeof record.response_id === "string" && record.response_id.trim().length > 0 &&
      typeof record.content_hash === "string" && record.content_hash.trim().length > 0 &&
      evidence !== null && typeof evidence === "object" &&
      evidence.schema_version === 1 &&
      evidence.decision === "confirmed" &&
      evidence.response_id === record.response_id &&
      evidence.content_hash === record.content_hash &&
      typeof evidence.rule_id === "string" && evidence.rule_id.trim().length > 0 &&
      Array.isArray(evidence.signals) && evidence.signals.length > 0 &&
      evidence.signals.every(signal => signal && typeof signal.type === "string" && signal.type.trim().length > 0) &&
      typeof evidence.confirmed_at === "string" &&
      Number.isFinite(Date.parse(evidence.confirmed_at));
  }

  // 从多个 text/code 内容段中定位完整的 CLEA Response Envelope；不拼接跨段内容，避免制造伪 JSON。
  function extractProtocolCandidates(content) {
    const candidates = [];
    if (!Array.isArray(content)) return candidates;
    for (let segmentIndex = 0; segmentIndex < content.length; segmentIndex++) {
      const item = content[segmentIndex];
      if (!item || (item.type !== "text" && item.type !== "code") || typeof item.text !== "string") continue;
      const source = item.text;
      if (source.length > MAX_RESPONSE_LENGTH * 2) continue;
      for (let start = 0; start < source.length; start++) {
        if (source[start] !== "{") continue;
        let depth = 0;
        let inString = false;
        let escaped = false;
        let end = -1;
        for (let index = start; index < source.length; index++) {
          const char = source[index];
          if (inString) {
            if (escaped) escaped = false;
            else if (char === "\\\\") escaped = true;
            else if (char === '"') inString = false;
            continue;
          }
          if (char === '"') { inString = true; continue; }
          if (char === "{") depth++;
          else if (char === "}") {
            depth--;
            if (depth === 0) { end = index + 1; break; }
            if (depth < 0) break;
          }
        }
        if (end < 0) continue;
        const raw = source.slice(start, end).trim();
        // 只将明确标记为 CLEA-RESPONSE 的 JSON 对象作为协议候选。
        if (!/"protocol"\\s*:\\s*"CLEA-RESPONSE"/.test(raw)) continue;
        candidates.push({ raw, segment_index: segmentIndex, segment_type: item.type });
        start = end - 1;
      }
    }
    return candidates;
  }

  // 依次执行响应资格、协议候选定位、原始 JSON、封套、任务和完成证据校验，并返回明确分类。
  function parseResponseDetailed(record) {
    // 统一拒绝结果格式，便于运行日志和侧边栏展示具体失败阶段。
    const reject = (code, reason) => {
      console.info("[CLEA][Trace][protocol-parser]", {
        response_id: record?.response_id || null,
        outcome: "rejected", code, reason,
        content_count: Array.isArray(record?.content) ? record.content.length : null,
        segment_types: Array.isArray(record?.content) ? record.content.map(item => item?.type || null) : []
      });
      return { outcome: "rejected", code, reason };
    };
    console.info("[CLEA][Trace][protocol-parser:start]", {
      response_id: record?.response_id || null,
      role: record?.role || null,
      status: record?.status || null,
      completion_status: record?.completion_status || null,
      content_count: Array.isArray(record?.content) ? record.content.length : null,
      segments: Array.isArray(record?.content) ? record.content.map((item, index) => ({
        index, type: item?.type,
        text_length: typeof item?.text === "string" ? item.text.length : null,
        starts_with_json: typeof item?.text === "string" ? item.text.trimStart().startsWith("{") : false
      })) : []
    });
    if (!record || record.role !== "assistant") return reject("ROLE_NOT_ASSISTANT", "消息不是 assistant");
    if (record.status !== "observed") return reject("MESSAGE_NOT_OBSERVED", "消息尚未达到 observed 状态");
    if (record.completion_status === "confirmed" && !hasConfirmedCompletionEvidence(record)) {
      return reject("COMPLETION_EVIDENCE_INVALID", "生成完成证据缺失、无效或未绑定当前响应内容；拒绝解析");
    }
    if (typeof record.response_id !== "string" || !record.response_id.trim()) return reject("RESPONSE_ID_MISSING", "缺少稳定 response_id");
    if (!Array.isArray(record.content)) return reject("CONTENT_INVALID", "响应内容结构无效");
    const candidates = extractProtocolCandidates(record.content);
    if (!candidates.length) return reject("PROTOCOL_CANDIDATE_NOT_FOUND", "未在 text/code 内容段中找到完整的 CLEA-RESPONSE JSON 封套");
    if (candidates.length > 1) return reject("PROTOCOL_CANDIDATE_AMBIGUOUS", "响应中发现多个 CLEA-RESPONSE JSON 封套，拒绝自动选择");
    const raw = candidates[0].raw;
    if (!raw) return reject("CONTENT_EMPTY", "协议内容为空");
    if (utf8Length(raw) > MAX_RESPONSE_LENGTH) return reject("RESPONSE_TOO_LARGE", "协议 JSON 超过 64 KiB 限制");
    try {
      if (hasDuplicateKeys(raw)) return reject("DUPLICATE_JSON_KEYS", "JSON 存在重复对象键");
      let envelope;
      try { envelope = JSON.parse(raw); }
      catch (_error) { return reject("JSON_INVALID", "JSON 语法无效"); }
      if (!envelope || typeof envelope !== "object" || Array.isArray(envelope)) return reject("ENVELOPE_NOT_OBJECT", "外层封套必须是 JSON 对象");
      const keys = Object.keys(envelope);
      if (keys.length !== ENVELOPE_KEYS.length || ENVELOPE_KEYS.some(key => !Object.prototype.hasOwnProperty.call(envelope, key))) return reject("ENVELOPE_KEYS_INVALID", "外层封套必须且只能包含 protocol、version、message_type、task");
      if (envelope.protocol !== "CLEA-RESPONSE" || envelope.version !== "1.0" || envelope.message_type !== "task_proposal") return reject("ENVELOPE_CONSTANTS_INVALID", "外层协议标识、版本或消息类型不匹配");
      const task = envelope.task;
      const taskError = validateTask(task);
      if (taskError) return reject("TASK_INVALID", taskError);
      // 结构有效但完成状态未确认：只返回待确认观察，绝不生成 candidate/task。
      if (!hasConfirmedCompletionEvidence(record)) {
        console.info("[CLEA][Trace][protocol-parser]", {
          response_id: record.response_id, outcome: "pending_confirmation", code: "COMPLETION_UNCONFIRMED"
        });
        return {
          outcome: "pending_confirmation",
          code: "COMPLETION_UNCONFIRMED",
          reason: "发现结构有效的 CLEA 协议响应，但生成完成状态尚未获得可靠确认；仅记录待确认结果，不创建任务候选。",
          observation: {
            response_id: record.response_id,
            task_id: task.task_id,
            title: task.title
          }
        };
      }
      console.info("[CLEA][Trace][protocol-parser]", {
        response_id: record.response_id, outcome: "validated", code: "PROTOCOL_VALIDATED"
      });
      return {
        outcome: "validated",
        code: "PROTOCOL_VALIDATED",
        reason: "Response Envelope 与 Task Protocol 均通过扩展侧结构校验",
        candidate: {
          status: "validated",
          task_id: task.task_id,
          title: task.title,
          task,
          response_id: record.response_id,
          raw
        }
      };
    } catch (_error) {
      return reject("PARSER_INTERNAL_ERROR", "解析器处理异常；详细异常未写入诊断记录");
    }
  }

  // 兼容旧接口：只有 fully validated 的结果才转换为候选数组。
  function parseResponse(record) {
    const result = parseResponseDetailed(record);
    return result.outcome === "validated" ? [result.candidate] : [];
  }

  globalThis.CLEA_PROTOCOL_PARSE_RESPONSE = parseResponse;
  globalThis.CLEA_PROTOCOL_PARSE_RESPONSE_DETAILED = parseResponseDetailed;
})();