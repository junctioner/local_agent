(() => {
  // Review approval is Host-persisted after revalidation; it never invokes an executor.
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

  function createTaskReviewHandler({ browser, contract, transition, isExtensionPageSender, getWriteQueue, setWriteQueue, nativeMessaging, extensionBuild }) {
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
      if (!["approve", "reject", "skip"].includes(decision)) {
        return Promise.resolve(contract.failure(message, "TASK_REVIEW_DECISION_INVALID", "审核决定无效"));
      }

      const operation = getWriteQueue().then(async () => {
        const stored = await browser.storage.local.get("clea.protocolTasks");
        const tasks = Array.isArray(stored["clea.protocolTasks"])
          ? [...stored["clea.protocolTasks"]] : [];
        const index = tasks.findIndex(item => item.task_id === taskId);
        if (index < 0) return { error: { code: "TASK_NOT_FOUND", message: "未找到对应任务" } };

        const task = tasks[index];
        const blockIdentity = readPowerShellBlockIdentity(task);
        if (blockIdentity.present && !blockIdentity.valid) {
          return { error: { code: "TASK_BLOCK_IDENTITY_INVALID",
            message: "PowerShell 代码块分组身份与任务元数据不一致，拒绝审核" } };
        }
        if (task.status !== "pending_confirmation" ||
            !["powershell_code_block", "powershell_file_attachment"].includes(task.source_kind)) {
          return { error: { code: "TASK_NOT_REVIEWABLE", message: "任务不是待审核的 PowerShell 候选" } };
        }
        let hostReviewReceipt = null;
        let hostTaskReceipt = null;
        let reviewedAt = new Date().toISOString();
        if (decision === "approve") {
          if (task.source_kind !== "powershell_code_block") {
            return { error: { code: "TASK_REVIEW_SOURCE_UNSUPPORTED",
              message: "当前 Host 审核持久化仅支持 PowerShell 代码块；附件任务暂不批准" } };
          }
          const script = task.task?.parameters?.script;
          if (typeof script !== "string" || !script.trim() || script.length > 64 * 1024 ||
              task.raw !== script || task.task?.executor !== "powershell" ||
              task.task?.action !== "run_script") {
            return { error: { code: "TASK_REVIEW_SCRIPT_INVALID",
              message: "PowerShell 脚本内容与候选记录不一致，拒绝批准" } };
          }
          if (typeof nativeMessaging?.recordExtensionReviewApproval !== "function") {
            return { error: { code: "NATIVE_CLIENT_UNAVAILABLE",
              message: "Native Messaging 审核持久化客户端未加载；任务仍保持待审核" } };
          }
          const identityKey = "clea.reviewerId";
          const identity = await browser.storage.local.get(identityKey);
          let reviewerId = identity[identityKey];
          if (typeof reviewerId !== "string" || !/^clea-reviewer-[a-f0-9-]{36}$/.test(reviewerId)) {
            if (typeof globalThis.crypto?.randomUUID !== "function") {
              return { error: { code: "REVIEWER_ID_UNAVAILABLE",
                message: "无法建立本地审核者标识；任务仍保持待审核" } };
            }
            reviewerId = "clea-reviewer-" + globalThis.crypto.randomUUID();
            await browser.storage.local.set({ [identityKey]: reviewerId });
          }
          const hostTask = {
            ...task.task,
            protocol: "CLEA",
            version: "1.0",
            task_id: task.task_id
          };
          const persisted = await nativeMessaging.recordExtensionReviewApproval(
            browser.runtime, extensionBuild, hostTask, reviewerId, reviewedAt
          );
          if (!persisted?.recorded || !persisted.receipt) {
            return { error: { code: "HOST_REVIEW_PERSIST_FAILED",
              message: persisted?.error || "Host 未确认审核记录；任务仍保持待审核" } };
          }
          hostReviewReceipt = persisted.receipt;
          reviewedAt = persisted.receipt.reviewed_at_utc;
          hostTaskReceipt = persisted.task_receipt || null;
        }
        const nextStatus = decision === "approve" ? "review_approved"
          : decision === "skip" ? "skipped" : "rejected";
        const moved = transition(task, nextStatus, {
          actor: "user", action: "manual_review", decision, execution_started: false
        });
        if (!moved?.ok) {
          return { error: { code: "TASK_REVIEW_TRANSITION_REJECTED",
            message: moved?.error || "任务状态转换失败" } };
        }
        tasks[index] = {
          ...moved.task,
          review_decision: decision,
          reviewed_at: reviewedAt,
          execution_started: false,
          ...(hostReviewReceipt ? {
            host_review_receipt: hostReviewReceipt,
            host_task_receipt: hostTaskReceipt
          } : {}),
          ...(decision === "approve" && blockIdentity.present
            ? { reviewed_block_identity: blockIdentity } : {})
        };
        await browser.storage.local.set({ "clea.protocolTasks": tasks });
        let sessionCleanup = null;
        if (blockIdentity.present) {
          const groupBlocks = tasks.filter(item => item.task_group_id === blockIdentity.task_group_id);
          const finalSequence = groupBlocks.reduce((max, item) =>
            Number.isInteger(item.block_sequence) ? Math.max(max, item.block_sequence) : max, -1);
          const rejectCancelsGroup = decision === "reject";
          const skippedFinalBlock = decision === "skip" &&
            blockIdentity.block_sequence === finalSequence;
          if (rejectCancelsGroup || skippedFinalBlock) {
            const cleanupReason = rejectCancelsGroup ? "task_group_cancelled" : "task_group_completed";
            const attemptedAt = new Date().toISOString();
            if (typeof nativeMessaging?.closePowerShellGroupSession !== "function") {
              sessionCleanup = { closed: false, error: "Native Host 会话清理客户端不可用" };
            } else {
              try {
                sessionCleanup = await nativeMessaging.closePowerShellGroupSession(
                  browser.runtime, extensionBuild, blockIdentity.task_group_id, cleanupReason
                );
                if (!sessionCleanup?.closed) {
                  sessionCleanup = {
                    ...(sessionCleanup || {}),
                    closed: false,
                    error: sessionCleanup?.error || "Native Host 未确认关闭任务组会话"
                  };
                }
              } catch (error) {
                sessionCleanup = { closed: false, error: error?.message || "任务组会话清理异常" };
              }
            }
            tasks[index] = {
              ...tasks[index],
              session_cleanup: {
                status: sessionCleanup.closed ? "closed" : "failed",
                reason: cleanupReason,
                attempted_at: attemptedAt,
                error: sessionCleanup.closed ? null : sessionCleanup.error
              }
            };
            await browser.storage.local.set({ "clea.protocolTasks": tasks });
          }
        }
        return { task: tasks[index], session_cleanup: sessionCleanup };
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
            execution_started: false,
            host_review_receipt: result.task.host_review_receipt || null,
            session_cleanup: result.session_cleanup
          })
      ).catch(error => contract.failure(message, "TASK_REVIEW_FAILED",
        error?.message || "保存审核结果失败"));
    };
  }

  globalThis.CLEA_CREATE_TASK_REVIEW_HANDLER = createTaskReviewHandler;
})();
