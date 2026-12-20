(() => {
  // This handler records a separate user authorization decision only.
  // It does not contact Native Host, start a process, or mark execution as started.
  function createTaskExecutionAuthorizationHandler({
    browser, contract, transition, isExtensionPageSender, getWriteQueue, setWriteQueue
  }) {
    return function authorizeTaskExecution(message, sender) {
      if (!isExtensionPageSender(sender)) {
        return Promise.resolve(contract.failure(message, "UNTRUSTED_EXTENSION_MESSAGE",
          "该消息只允许由 CLEA 扩展页面发起"));
      }
      const taskId = message.payload?.task_id;
      if (typeof taskId !== "string" || !/^[A-Za-z0-9._-]{8,128}$/.test(taskId)) {
        return Promise.resolve(contract.failure(message, "TASK_ID_INVALID", "任务 ID 无效"));
      }

      const operation = getWriteQueue().then(async () => {
        const stored = await browser.storage.local.get("clea.protocolTasks");
        const tasks = Array.isArray(stored["clea.protocolTasks"])
          ? [...stored["clea.protocolTasks"]] : [];
        const index = tasks.findIndex(item => item.task_id === taskId);
        if (index < 0) return { error: { code: "TASK_NOT_FOUND", message: "未找到对应任务" } };

        const task = tasks[index];
        const script = task.task?.parameters?.script;
        const validScript = typeof script === "string" && script.trim().length > 0 &&
          script.length <= 64 * 1024 && task.raw === script;
        if (task.status !== "review_approved" || task.review_decision !== "approve" ||
            task.source_kind !== "powershell_code_block" ||
            !["powershell", "pwsh", "ps1"].includes(String(task.language || "").toLowerCase()) ||
            task.task?.executor !== "powershell" || task.task?.action !== "run_script" ||
            !validScript || task.execution_started === true || task.execution_authorization) {
          return { error: { code: "TASK_NOT_EXECUTION_ELIGIBLE",
            message: "任务未通过人工审核、来源不是 PowerShell 代码块，或脚本内容/状态不符合执行授权要求" } };
        }

        const moved = transition(task, "approved", {
          actor: "user", action: "explicit_execution_authorization",
          execution_started: false, execution_enabled: false
        });
        if (!moved?.ok) {
          return { error: { code: "TASK_EXECUTION_AUTHORIZATION_REJECTED",
            message: moved?.error || "执行授权状态转换失败" } };
        }
        const authorizedAt = new Date().toISOString();
        tasks[index] = {
          ...moved.task,
          execution_authorization: {
            actor: "user",
            authorized_at: authorizedAt,
            source_kind: "powershell_code_block",
            execution_started: false,
            execution_enabled: false
          }
        };
        await browser.storage.local.set({ "clea.protocolTasks": tasks });
        return { task: tasks[index] };
      });

      setWriteQueue(operation.catch(error => {
        console.error("CLEA PowerShell execution authorization failed", error);
      }));
      return operation.then(result => result.error
        ? contract.failure(message, result.error.code, result.error.message)
        : contract.success(message, {
            task_id: result.task.task_id,
            status: result.task.status,
            authorized_at: result.task.execution_authorization.authorized_at,
            execution_started: false,
            execution_enabled: false
          })
      ).catch(error => contract.failure(message, "TASK_EXECUTION_AUTHORIZATION_FAILED",
        error?.message || "保存执行授权失败"));
    };
  }

  globalThis.CLEA_CREATE_TASK_EXECUTION_AUTHORIZATION_HANDLER =
    createTaskExecutionAuthorizationHandler;
})();