(() => {
  const TASK_STATES = new Set([
    "detected", "validating", "validated", "rejected", "pending_policy",
    "pending_confirmation", "skipped", "review_approved", "approved", "running", "succeeded", "failed",
    "timed_out", "partially_completed", "cancelled", "interrupted",
    "result_ready", "draft_inserted", "user_review", "conflict"
  ]);

  const TRANSITIONS = {
    detected: ["validating", "rejected"],
    validating: ["validated", "rejected"],
    validated: ["pending_policy", "rejected", "cancelled"],
    pending_policy: ["pending_confirmation", "rejected", "cancelled"],
    pending_confirmation: ["review_approved", "rejected", "skipped", "cancelled"],
    // A second, explicit user action is required to authorize execution.
    review_approved: ["approved"],
    approved: ["running", "cancelled"],
    running: ["succeeded", "failed", "timed_out", "partially_completed", "interrupted"],
    succeeded: ["result_ready"],
    failed: ["result_ready"],
    timed_out: ["result_ready"],
    partially_completed: ["result_ready"],
    interrupted: ["result_ready"],
    result_ready: ["draft_inserted", "user_review"],
    draft_inserted: ["user_review"],
    rejected: [],
    skipped: [],
    cancelled: [],
    user_review: [],
    conflict: []
  };

  function canonicalize(value) {
    if (Array.isArray(value)) return "[" + value.map(canonicalize).join(",") + "]";
    if (value && typeof value === "object") {
      return "{" + Object.keys(value).sort().map(key =>
        JSON.stringify(key) + ":" + canonicalize(value[key])
      ).join(",") + "}";
    }
    return JSON.stringify(value);
  }

  function transition(task, nextState, details = {}) {
    if (!task || !TASK_STATES.has(task.status)) return { ok: false, error: "当前任务状态无效" };
    if (!TASK_STATES.has(nextState)) return { ok: false, error: "目标任务状态无效" };
    if (!(TRANSITIONS[task.status] || []).includes(nextState)) {
      return { ok: false, error: "不允许的状态转换：" + task.status + " -> " + nextState };
    }
    const now = new Date().toISOString();
    return {
      ok: true,
      task: {
        ...task,
        status: nextState,
        updated_at: now,
        state_history: [
          ...(Array.isArray(task.state_history) ? task.state_history : []),
          { from: task.status, to: nextState, at: now, details }
        ].slice(-100)
      }
    };
  }

  function upsertCandidates(existingTasks, existingConflicts, candidates, record) {
    const responseId = record.response_id;
    const now = record.captured_at || new Date().toISOString();
    let tasks = Array.isArray(existingTasks) ? existingTasks.map(task => ({
      ...task,
      source_response_ids: Array.isArray(task.source_response_ids)
        ? [...new Set(task.source_response_ids)]
        : (task.response_id ? [task.response_id] : [])
    })) : [];
    const conflicts = Array.isArray(existingConflicts) ? [...existingConflicts] : [];

    // Reconcile response-scoped rejected placeholders on each response update.
    // This prevents a transient incomplete streaming block from remaining after completion.
    tasks = tasks.filter(task => !(
      task.status === "rejected" &&
      task.response_id === responseId &&
      String(task.task_key || "").startsWith("rejected:")
    ));

    (Array.isArray(candidates) ? candidates : []).forEach((candidate, index) => {
      const isValid = ["validated", "pending_confirmation"].includes(candidate.status) &&
        candidate.task && candidate.task_id;
      if (!isValid) {
        const key = "rejected:" + responseId + ":block:" + index;
        tasks.push({
          task_key: key,
          response_id: responseId,
          source_response_ids: [responseId],
          conversation_id: record.conversation_id || null,
          role: record.role,
          title: candidate.title || "未命名任务",
          task_id: candidate.task_id || null,
          status: "rejected",
          error: candidate.error || "协议结构验证失败",
          task: null,
          raw: candidate.raw || "",
          first_seen_at: now,
          last_seen_at: now,
          updated_at: now
        });
        return;
      }

      const taskId = candidate.task_id;
      const fingerprint = canonicalize(candidate.task);
      // Rejected parser records are not canonical tasks and cannot reserve a task_id.
      const existing = tasks.find(task =>
        task.task_id === taskId && task.status !== "conflict" && task.task
      );

      if (existing) {
        // Migrate M2.1 records that predate task_fingerprint.
        if (canonicalize(existing.task) !== fingerprint) {
          const conflictKey = taskId + ":" + fingerprint;
          if (!conflicts.some(item => item.conflict_key === conflictKey)) {
            conflicts.push({
              conflict_key: conflictKey,
              task_key: "conflict:" + conflictKey,
              task_id: taskId,
              title: candidate.title || "任务 ID 冲突",
              status: "conflict",
              error: "相同 task_id 对应不同任务内容；原任务未被覆盖，冲突任务禁止执行。",
              response_id: responseId,
              raw: candidate.raw || "",
              detected_at: now
            });
          }
          return;
        }
        if (!existing.source_response_ids.includes(responseId)) existing.source_response_ids.push(responseId);
        existing.last_seen_at = now;
        existing.updated_at = now;
        existing.seen_count = existing.source_response_ids.length;
        return;
      }

      tasks.push({
        task_key: taskId,
        response_id: responseId,
        source_response_ids: [responseId],
        conversation_id: record.conversation_id || null,
        role: record.role,
        title: candidate.title || "未命名任务",
        task_id: taskId,
        status: candidate.status,
        error: null,
        source_kind: candidate.source_kind || null,
        language: candidate.language || null,
        block_index: Number.isInteger(candidate.block_index) ? candidate.block_index : null,
        task_group_id: candidate.task_group_id || candidate.task?.metadata?.task_group_id || null,
        code_block_id: candidate.code_block_id || candidate.task?.metadata?.code_block_id || null,
        block_sequence: Number.isInteger(candidate.block_sequence)
          ? candidate.block_sequence
          : (Number.isInteger(candidate.block_index) ? candidate.block_index : null),
        source_file: candidate.source_file || null,
        task: candidate.task,
        raw: candidate.raw || "",
        first_seen_at: now,
        last_seen_at: now,
        updated_at: now,
        seen_count: 1,
        state_history: [{ from: null, to: candidate.status, at: now, details: {
          source: candidate.source_kind || "protocol_parser"
        } }]
      });
    });

    tasks.sort((a, b) => String(a.first_seen_at || "").localeCompare(String(b.first_seen_at || "")));
    return { tasks: tasks.slice(-200), conflicts: conflicts.slice(-200) };
  }

  globalThis.CLEA_TASK_STATES = TASK_STATES;
  globalThis.CLEA_TASK_TRANSITIONS = TRANSITIONS;
  globalThis.CLEA_TASK_TRANSITION = transition;
  globalThis.CLEA_TASK_UPSERT_CANDIDATES = upsertCandidates;
})();