(() => {
  // The approved sidebar review is a one-shot development-only permit.
  // It is not formal trusted authorization or proof of an OS-level gesture.
  function readPowerShellBlockIdentity(taskRecord) {
    const metadata = taskRecord?.task?.metadata;
    const values = [
      taskRecord?.task_group_id, taskRecord?.code_block_id, taskRecord?.block_sequence,
      metadata?.task_group_id, metadata?.code_block_id, metadata?.block_sequence
    ];
    if (values.every(value => value === undefined || value === null)) return { present: false };
    const validGroupId = value => typeof value === "string" &&
      /^clea-ps-group-[A-Za-z0-9._-]{8,120}$/.test(value);
    const validBlockId = value => typeof value === "string" &&
      /^clea-ps-block-[A-Za-z0-9._-]{8,120}$/.test(value);
    if (!validGroupId(taskRecord?.task_group_id) ||
        !validBlockId(taskRecord?.code_block_id) ||
        !Number.isInteger(taskRecord?.block_sequence) || taskRecord.block_sequence < 0 ||
        metadata?.task_group_id !== taskRecord.task_group_id ||
        metadata?.code_block_id !== taskRecord.code_block_id ||
        metadata?.block_sequence !== taskRecord.block_sequence) {
      return { present: true, valid: false };
    }
    return {
      present: true, valid: true,
      task_group_id: taskRecord.task_group_id,
      code_block_id: taskRecord.code_block_id,
      block_sequence: taskRecord.block_sequence
    };
  }

  function createTaskExecutionAuthorizationHandler({
    browser, contract, isExtensionPageSender, getWriteQueue, setWriteQueue,
    nativeMessaging, extensionBuild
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
        const blockIdentity = readPowerShellBlockIdentity(task);
        const reviewedIdentity = task.reviewed_block_identity;
        if (blockIdentity.present && (!blockIdentity.valid ||
            !reviewedIdentity || reviewedIdentity.task_group_id !== blockIdentity.task_group_id ||
            reviewedIdentity.code_block_id !== blockIdentity.code_block_id ||
            reviewedIdentity.block_sequence !== blockIdentity.block_sequence)) {
          return { error: { code: "TASK_BLOCK_IDENTITY_REVIEW_MISMATCH",
            message: "代码块身份与审核时记录不一致，拒绝执行" } };
        }
        const script = task.task?.parameters?.script;
        const validScript = typeof script === "string" && script.trim().length > 0 &&
          script.length <= 64 * 1024 && task.raw === script;
        const reviewReceipt = task.host_review_receipt;
        if (task.status !== "review_approved" || task.review_decision !== "approve" ||
            task.source_kind !== "powershell_code_block" ||
            !["powershell", "pwsh", "ps1"].includes(String(task.language || "").toLowerCase()) ||
            task.task?.executor !== "powershell" || task.task?.action !== "run_script" ||
            !validScript || task.execution_started === true ||
            !reviewReceipt || reviewReceipt.recorded !== true ||
            task.execution_intent?.execution_intent_id) {
          return { error: { code: "TASK_NOT_EXECUTION_ELIGIBLE",
            message: "任务未完成 Host 人工审核持久化，或脚本/任务状态不符合执行请求要求" } };
        }
        if (typeof nativeMessaging?.recordExecutionIntent !== "function") {
          return { error: { code: "NATIVE_CLIENT_UNAVAILABLE",
            message: "Native Messaging 执行请求客户端未加载；任务状态未改变" } };
        }

        if (typeof nativeMessaging?.executeDevelopmentPowerShell !== "function") {
          return { error: { code: "NATIVE_EXECUTOR_UNAVAILABLE",
            message: "Native Messaging PowerShell 执行客户端未加载；任务状态未改变" } };
        }

        const identityKey = "clea.reviewerId";
        const identity = await browser.storage.local.get(identityKey);
        const reviewerId = identity[identityKey];
        if (typeof reviewerId !== "string" || !/^clea-reviewer-[a-f0-9-]{36}$/.test(reviewerId)) {
          return { error: { code: "REVIEWER_ID_UNAVAILABLE",
            message: "无法验证审核者标识；请重新完成任务审核" } };
        }
        const requestedAt = new Date().toISOString();
        const persisted = await nativeMessaging.recordExecutionIntent(
          browser.runtime,
          extensionBuild,
          { ...task.task, protocol: "CLEA", version: "1.0", task_id: task.task_id },
          reviewReceipt,
          reviewerId,
          requestedAt
        );
        if (!persisted?.recorded || !persisted.receipt) {
          return { error: { code: "HOST_EXECUTION_INTENT_PERSIST_FAILED",
            message: persisted?.error || "Host 未确认执行请求；任务状态未改变" } };
        }
        // Persist the one-shot intent before dispatch. If the extension stops after
        // Host execution starts, the next sidebar load can recover by this receipt.
        tasks[index] = {
          ...task,
          execution_intent: persisted.receipt,
          execution_permit_kind: "development_temporary",
          execution_authorized: false,
          execution_started: false,
          execution_enabled: false
        };
        await browser.storage.local.set({ "clea.protocolTasks": tasks });

        const sessionContext = blockIdentity.present ? {
          task_group_id: blockIdentity.task_group_id,
          code_block_id: blockIdentity.code_block_id,
          block_sequence: blockIdentity.block_sequence
        } : null;
        let execution;
        let executionResult;
        try {
          execution = await nativeMessaging.executeDevelopmentPowerShell(
            browser.runtime, extensionBuild, persisted.receipt, sessionContext
          );
          if (execution?.executed && execution.result &&
              ["completed", "failed", "timed_out"].includes(execution.result.status)) {
            executionResult = { ...execution.result };
          } else {
            // A lost/invalid acknowledgement is not proof that execution failed.
            // Keep the queue blocked until the durable Host attempt is queried.
            executionResult = {
              status: "unknown",
              error: execution?.error || "Host 执行结果尚未确认"
            };
          }
        } catch (error) {
          executionResult = {
            status: "unknown",
            error: error?.message || "PowerShell 执行通信中断；结果尚未确认"
          };
        }

        // Only a Host-confirmed terminal result advances this queue item.
        tasks[index] = {
          ...tasks[index],
          execution_started: true,
          host_execution_result: executionResult,
          execution_outcome: executionResult.status === "completed" ? "succeeded"
            : ["failed", "timed_out"].includes(executionResult.status) ? "failed" : "unknown"
        };
        await browser.storage.local.set({ "clea.protocolTasks": tasks });

        // Keep a task-group session alive after an individual command failure so
        // the next block in the same group can continue using the shared context.
        let sessionCleanup = null;
        // A manually operated terminal is intentionally long-lived across individual
        // commands; its session expires through the Host's normal idle-session policy.
        if (blockIdentity.present && task.manual_terminal_session !== true &&
            ["completed", "failed", "timed_out"].includes(executionResult.status)) {
          const groupBlocks = tasks.filter(item => item.task_group_id === blockIdentity.task_group_id);
          const finalSequence = groupBlocks.reduce((max, item) =>
            Number.isInteger(item.block_sequence) ? Math.max(max, item.block_sequence) : max, -1);
          if (blockIdentity.block_sequence === finalSequence) {
            if (typeof nativeMessaging?.closePowerShellGroupSession !== "function") {
              sessionCleanup = {
                closed: false,
                warning: "最后一个代码块已有执行结果，但任务组会话清理客户端不可用"
              };
            } else {
              try {
                sessionCleanup = await nativeMessaging.closePowerShellGroupSession(
                  browser.runtime, extensionBuild, blockIdentity.task_group_id, "task_group_completed"
                );
                if (!sessionCleanup?.closed && sessionCleanup?.error) {
                  sessionCleanup = { ...sessionCleanup, warning: sessionCleanup.error };
                }
              } catch (error) {
                sessionCleanup = {
                  closed: false,
                  warning: error?.message || "任务组会话清理失败"
                };
              }
            }
          }
        }
        return { task: tasks[index], execution_result: executionResult, session_cleanup: sessionCleanup };
      });

      setWriteQueue(operation.catch(error => {
        console.error("CLEA PowerShell execution intent request failed", error);
      }));
      return operation.then(result => result.error
        ? contract.failure(message, result.error.code, result.error.message)
        : contract.success(message, {
            task_id: result.task.task_id,
            task_group_id: result.task.task_group_id || null,
            code_block_id: result.task.code_block_id || null,
            block_sequence: Number.isInteger(result.task.block_sequence) ? result.task.block_sequence : null,
            status: result.task.status,
            execution_intent_id: result.task.execution_intent.execution_intent_id,
            execution_permit_kind: "development_temporary",
            execution_authorized: false,
            execution_started: true,
            execution_enabled: false,
            execution_result: result.execution_result,
            session_cleanup: result.session_cleanup
          })
      ).catch(error => contract.failure(message, "TASK_EXECUTION_AUTHORIZATION_FAILED",
        error?.message || "保存执行请求失败"));
    };
  }

  globalThis.CLEA_CREATE_TASK_EXECUTION_AUTHORIZATION_HANDLER =
    createTaskExecutionAuthorizationHandler;
})();
