(() => {
  const MAX_DRAFT_LENGTH = 48000;

  function buildResultDraft(task) {
    if (!task || typeof task !== "object" ||
        typeof task.task_id !== "string" ||
        task.host_receipt?.status !== "received" ||
        task.host_result?.found !== true ||
        task.host_result?.execution_verified !== false ||
        task.host_result?.execution_enabled !== false) {
      throw new TypeError("A registered task with an unverified result snapshot is required");
    }
    const snapshot = task.host_result;
    const result = snapshot.result;
    if (!result || result.task_id !== task.task_id ||
        typeof result.result_id !== "string" ||
        !["completed", "failed", "partial"].includes(result.outcome) ||
        typeof result.summary !== "string" || !result.summary.trim() || result.summary.length > 1000 ||
        typeof result.output !== "string" || result.output.length > 32768 ||
        typeof result.error !== "string" || result.error.length > 2000 ||
        result.source !== "host_internal" || result.execution_verified !== false) {
      throw new TypeError("Windows result snapshot failed validation");
    }
    const lines = [
      "[CLEA Windows 任务结果草稿]",
      "任务：" + String(task.title || "未命名任务"),
      "Task ID：" + task.task_id,
      "结果报告：" + result.outcome,
      "摘要：" + result.summary
    ];
    if (result.output) lines.push("", "输出：", result.output);
    if (result.error) lines.push("", "错误信息：", result.error);
    lines.push(
      "",
      "结果来源：Windows Native Host（host_internal）",
      "结果 ID：" + result.result_id,
      "记录时间：" + String(snapshot.recorded_at || "未知"),
      "结果 SHA-256：" + String(snapshot.result_sha256 || "未知"),
      "执行真实性：未验证（execution_verified=false）",
      "执行开关：关闭",
      "说明：以上内容是本地结果报告，不构成任务已真实执行的证明。"
    );
    const draft = lines.join("\n");
    if (draft.length > MAX_DRAFT_LENGTH) throw new RangeError("Result draft exceeds the size limit");
    return draft;
  }

  globalThis.CLEA_BUILD_RESULT_DRAFT = buildResultDraft;
})();
