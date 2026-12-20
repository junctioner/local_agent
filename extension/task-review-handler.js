(() => {
  // Review is a bookkeeping decision only. It never invokes a policy, Native Host, or executor.
  function createTaskReviewHandler({ browser, contract, transition, isExtensionPageSender, getWriteQueue, setWriteQueue }) {
    return function handleTaskReview(message, sender) {
      if (!isExtensionPageSender(sender)) {
        return Promise.resolve(contract.failure(message, "UNTRUSTED_EXTENSION_MESSAGE",
          "该消息只允许由 CLEA 扩展页面发起"));
      }
      const taskId = message.payload?.task_id;
      const decision = message.payload?.decision;
      if (typeof taskId !== "string" || !/^[A-Za-z0-9._-]{8,128}$/.test(taskId)) {
        return Promise.resolve(contract.failure(message, "TASK_ID_INVALID", "任务 ID 无效"));
      }
      if (!["approve", "reject"].includes(decision)) {
        return Promise.resolve(contract.failure(message, "TASK_REVIEW_DECISION_INVALID", "审核决定无效"));
      }

      const operation = getWriteQueue().then(async () => {
        const stored = await browser.storage.local.get("clea.protocolTasks");
        const tasks = Array.isArray(stored["clea.protocolTasks"])
          ? [...stored["clea.protocolTasks"]] : [];
        const index = tasks.findIndex(item => item.task_id === taskId);
        if (index < 0) return { error: { code: "TASK_NOT_FOUND", message: "未找到对应任务" } };

        const task = tasks[index];
        if (task.status !== "pending_confirmation" ||
            !["powershell_code_block", "powershell_file_attachment"].includes(task.source_kind)) {
          return { error: { code: "TASK_NOT_REVIEWABLE", message: "任务不是待审核的 PowerShell 候选" } };
        }
        const nextStatus = decision === "approve" ? "review_approved" : "rejected";
        const moved = transition(task, nextStatus, {
          actor: "user", action: "manual_review", decision, execution_started: false
        });
        if (!moved?.ok) {
          return { error: { code: "TASK_REVIEW_TRANSITION_REJECTED",
            message: moved?.error || "任务状态转换失败" } };
        }
        const reviewedAt = new Date().toISOString();
        tasks[index] = {
          ...moved.task, review_decision: decision, reviewed_at: reviewedAt, execution_started: false
        };
        await browser.storage.local.set({ "clea.protocolTasks": tasks });
        return { task: tasks[index] };
      });

      setWriteQueue(operation.catch(error => {
        console.error("CLEA PowerShell task review failed", error);
      }));
      return operation.then(result => result.error
        ? contract.failure(message, result.error.code, result.error.message)
        : contract.success(message, {
            task_id: result.task.task_id,
            status: result.task.status,
            review_decision: result.task.review_decision,
            execution_started: false
          })
      ).catch(error => contract.failure(message, "TASK_REVIEW_FAILED",
        error?.message || "保存审核结果失败"));
    };
  }

  globalThis.CLEA_CREATE_TASK_REVIEW_HANDLER = createTaskReviewHandler;
})();
