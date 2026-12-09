(() => {
  const RULES = globalThis.CLEA_POLICY_RULES;

  function result(decision, code, message, extra = {}) {
    return {
      evaluator_version: "1.0",
      decision,
      code,
      message,
      execution_allowed: false,
      requires_confirmation: true,
      ...extra
    };
  }

  function normalizePath(value) {
    if (typeof value !== "string" || !value.trim()) {
      return { ok: false, code: "PATH_REQUIRED", message: "路径必须是非空字符串" };
    }
    if (value.includes("\0")) {
      return { ok: false, code: "PATH_INVALID", message: "路径包含 NUL 字符" };
    }
    const input = value.trim().replace(/\\/g, "/");
    if (input.startsWith("//")) {
      return { ok: false, code: "NETWORK_PATH_DENIED", message: "UNC 或网络路径禁止访问" };
    }
    const windows = /^[A-Za-z]:\//.test(input);
    const posix = input.startsWith("/");
    if (!windows && !posix) {
      return { ok: false, code: "PATH_NOT_ABSOLUTE", message: "必须提供绝对路径" };
    }
    const prefix = windows ? input.slice(0, 2).toLowerCase() : "";
    const rest = windows ? input.slice(3) : input.slice(1);
    const segments = rest.split("/");
    if (segments.some(part => part === "..")) {
      return { ok: false, code: "PATH_TRAVERSAL_DENIED", message: "路径包含 ..，拒绝路径逃逸" };
    }
    const normalized = segments.filter(part => part && part !== ".").join("/");
    return {
      ok: true,
      path: windows ? prefix + "/" + normalized : "/" + normalized,
      windows
    };
  }

  function isWithinRoot(candidate, root) {
    const c = normalizePath(candidate);
    const r = normalizePath(root);
    if (!c.ok || !r.ok || c.windows !== r.windows) return false;
    const left = c.windows ? c.path.toLowerCase() : c.path;
    const right = (c.windows ? r.path.toLowerCase() : r.path).replace(/\/$/, "");
    return left === right || left.startsWith(right + "/");
  }

  function evaluate(task) {
    if (!task || typeof task !== "object" || Array.isArray(task)) {
      return result("deny", "TASK_INVALID", "任务必须是对象");
    }
    if (!RULES || RULES.mode !== "deny_by_default") {
      return result("deny", "POLICY_UNAVAILABLE", "策略规则未加载或模式无效");
    }

    const executor = task.executor;
    const action = task.action;
    const executorRules = RULES.executors[executor];
    if (!executorRules ||
        !executorRules.candidate_actions ||
        Object.keys(executorRules.candidate_actions).length === 0) {
      return result("deny", "EXECUTOR_NOT_ALLOWED", "执行器没有开放任何候选动作");
    }
    const actionRule = executorRules.candidate_actions[action];
    if (!actionRule) {
      return result("deny", "ACTION_NOT_ALLOWED", "动作不在该执行器的候选白名单中");
    }

    const params = task.parameters;
    if (!params || typeof params !== "object" || Array.isArray(params)) {
      return result("deny", "PARAMETERS_INVALID", "parameters 必须为对象");
    }

    const schema = actionRule.parameters || {};
    const unknown = Object.keys(params).filter(key => !Object.prototype.hasOwnProperty.call(schema, key));
    if (unknown.length) {
      return result("deny", "UNKNOWN_PARAMETERS", "存在未声明参数：" + unknown.join(", "));
    }
    for (const [key, spec] of Object.entries(schema)) {
      const value = params[key];
      if (spec.required && (value === undefined || value === null || value === "")) {
        return result("deny", "PARAMETER_REQUIRED", "缺少必需参数：" + key);
      }
      if (value === undefined || value === null) continue;
      if (spec.type === "integer" &&
          (!Number.isInteger(value) ||
           (spec.minimum !== undefined && value < spec.minimum) ||
           (spec.maximum !== undefined && value > spec.maximum))) {
        return result("deny", "PARAMETER_OUT_OF_RANGE", key + " 必须是 " +
          spec.minimum + "-" + spec.maximum + " 范围内的整数");
      }
      if (spec.type === "path" && typeof value !== "string") {
        return result("deny", "PARAMETER_TYPE_INVALID", key + " 必须是路径字符串");
      }
    }

    if (task.timeout_seconds !== undefined &&
        (!Number.isInteger(task.timeout_seconds) ||
         task.timeout_seconds < 1 ||
         task.timeout_seconds > RULES.limits.max_timeout_seconds)) {
      return result("deny", "TIMEOUT_EXCEEDS_POLICY", "任务超时必须为 1-" +
        RULES.limits.max_timeout_seconds + " 秒");
    }
    if (task.confirmation !== "required") {
      return result("deny", "LOCAL_CONFIRMATION_REQUIRED", "本地策略要求用户确认，协议字段不能取消确认");
    }

    const pathKeys = Object.entries(schema)
      .filter(([, spec]) => spec.type === "path")
      .map(([key]) => key);
    for (const key of pathKeys) {
      const normalized = normalizePath(params[key]);
      if (!normalized.ok) return result("deny", normalized.code, key + "：" + normalized.message);
      const roots = RULES.filesystem.authorized_roots;
      if (!Array.isArray(roots) || roots.length === 0) {
        return result("deny", "NO_AUTHORIZED_ROOTS", "尚未配置授权目录，拒绝访问本地路径");
      }
      if (!roots.some(root => isWithinRoot(normalized.path, root))) {
        return result("deny", "PATH_OUTSIDE_AUTHORIZED_ROOT", "路径不在已授权目录范围内");
      }
    }

    const blockers = [];
    if (RULES.execution_enabled !== true) blockers.push("global_execution_disabled");
    if (executorRules.enabled !== true) blockers.push("executor_disabled");
    if (RULES.limits.allow_elevation !== true && task.parameters?.elevation === true) {
      return result("deny", "ELEVATION_DENIED", "禁止管理员提权");
    }

    return result(
      "allow_candidate",
      "CANDIDATE_POLICY_MATCH",
      "任务符合候选规则，但不代表获得执行授权；仍需独立授权与用户确认。",
      {
        executor,
        action,
        risk: actionRule.risk,
        execution_blockers: blockers,
        path_checks: "lexical_only_native_revalidation_required"
      }
    );
  }

  globalThis.CLEA_POLICY_EVALUATE = evaluate;
  globalThis.CLEA_POLICY_NORMALIZE_PATH = normalizePath;
})();
