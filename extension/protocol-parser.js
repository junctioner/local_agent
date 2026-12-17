(() => {
  const BEGIN = "[[CLEA:BEGIN]]";
  const END = "[[CLEA:END]]";
  const MAX_BLOCK_LENGTH = 64 * 1024;
  const REQUIRED = ["protocol", "version", "task_id", "task_type", "title", "executor", "action", "parameters"];
  const ALLOWED = new Set([...REQUIRED, "description", "confirmation", "result_mode", "timeout_seconds", "depends_on", "metadata"]);
  const TASK_TYPES = new Set(["command", "file", "code", "git", "data", "workflow", "python"]);
  const EXECUTORS = new Set(["powershell", "git", "python", "file", "data", "workflow"]);

  function validate(task) {
    if (!task || typeof task !== "object" || Array.isArray(task)) return "任务必须是 JSON 对象";
    const unknown = Object.keys(task).filter(key => !ALLOWED.has(key));
    if (unknown.length) return "存在未知字段：" + unknown.join(", ");
    for (const key of REQUIRED) {
      if (!Object.prototype.hasOwnProperty.call(task, key)) return "缺少必需字段：" + key;
    }
    if (task.protocol !== "CLEA") return "protocol 必须为 CLEA";
    if (task.version !== "1.0") return "不支持的协议版本";
    if (typeof task.task_id !== "string" || !/^[A-Za-z0-9._-]{8,128}$/.test(task.task_id)) return "task_id 格式无效";
    if (!TASK_TYPES.has(task.task_type)) return "未知 task_type";
    if (typeof task.title !== "string" || !task.title.trim() || task.title.length > 160) return "title 必须为 1-160 字符";
    if (typeof task.executor !== "string" || !EXECUTORS.has(task.executor)) return "未知 executor";
    if (typeof task.action !== "string" || !task.action.trim() || task.action.length > 80) return "action 必须为 1-80 字符";
    if (!task.parameters || typeof task.parameters !== "object" || Array.isArray(task.parameters)) return "parameters 必须为对象";
    if (task.description !== undefined && (typeof task.description !== "string" || task.description.length > 2000)) return "description 格式无效";
    if (task.confirmation !== undefined && !["required", "recommended", "none"].includes(task.confirmation)) return "confirmation 格式无效";
    if (task.result_mode !== undefined && task.result_mode !== "draft") return "result_mode 只能为 draft";
    if (task.timeout_seconds !== undefined && (!Number.isInteger(task.timeout_seconds) || task.timeout_seconds < 1 || task.timeout_seconds > 600)) return "timeout_seconds 必须为 1-600 的整数";
    if (task.depends_on !== undefined && (!Array.isArray(task.depends_on) || !task.depends_on.every(x => typeof x === "string") || new Set(task.depends_on).size !== task.depends_on.length)) return "depends_on 格式无效";
    if (task.metadata !== undefined && (!task.metadata || typeof task.metadata !== "object" || Array.isArray(task.metadata))) return "metadata 必须为对象";
    if (task.task_type === "git" && task.executor !== "git") return "git task_type 必须使用 git executor";
    if (task.task_type === "python" && task.executor !== "python") return "python task_type 必须使用 python executor";
    return null;
  }

  function parseResponse(record) {
    if (record?.role !== "assistant" || !Array.isArray(record.content)) return [];
    const source = record.content.filter(item => item && (item.type === "text" || item.type === "code")).map(item => typeof item.text === "string" ? item.text : "").filter(Boolean).join("\n");
    const results = [];
    let cursor = 0;
    while (true) {
      let start = source.indexOf(BEGIN, cursor);
      if (start < 0) break;
      let bodyStart = start + BEGIN.length;
      let end = source.indexOf(END, bodyStart);
      let nestedStart = source.indexOf(BEGIN, bodyStart);

      // Ignore marker mentions in explanatory prose when a real block begins
      // before the first following END marker.
      while (nestedStart >= 0 && (end < 0 || nestedStart < end)) {
        start = nestedStart;
        bodyStart = start + BEGIN.length;
        end = source.indexOf(END, bodyStart);
        nestedStart = source.indexOf(BEGIN, bodyStart);
      }

      if (end < 0) {
        results.push({ status: "rejected", error: "CLEA 协议块缺少结束标记", raw: source.slice(bodyStart, bodyStart + MAX_BLOCK_LENGTH) });
        break;
      }
      const raw = source.slice(bodyStart, end).trim();
      cursor = end + END.length;
      if (raw.length > MAX_BLOCK_LENGTH) {
        results.push({ status: "rejected", error: "协议块超过 64 KB 限制", raw: raw.slice(0, MAX_BLOCK_LENGTH) });
        continue;
      }
      try {
        const task = JSON.parse(raw);
        const error = validate(task);
        results.push({
          task_id: typeof task?.task_id === "string" ? task.task_id : null,
          title: typeof task?.title === "string" ? task.title : "未命名任务",
          status: error ? "rejected" : "validated",
          error,
          task: error ? null : task,
          raw
        });
      } catch (error) {
        results.push({ status: "rejected", error: "JSON 解析失败：" + error.message, raw });
      }
    }
    return results;
  }

  globalThis.CLEA_PROTOCOL_PARSE_RESPONSE = parseResponse;
})();