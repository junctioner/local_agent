(() => {
  function applyPolicy(tasks) {
    const list = Array.isArray(tasks) ? tasks.map(task => ({ ...task })) : [];
    return list.map(task => {
      // Only structurally validated tasks enter local policy evaluation.
      // Advanced states and parser-rejected placeholders are left untouched.
      if (task.status !== "validated" || !task.task) return task;

      let evaluation;
      try {
        if (typeof globalThis.CLEA_POLICY_EVALUATE !== "function") {
          throw new Error("策略评估器未加载");
        }
        evaluation = globalThis.CLEA_POLICY_EVALUATE(task.task);
        if (!evaluation || !["deny", "allow_candidate"].includes(evaluation.decision)) {
          evaluation = {
            evaluator_version: "unavailable",
            decision: "deny",
            code: "POLICY_EVALUATION_INVALID",
            message: "策略评估器返回无效结果"
          };
        }
      } catch (error) {
        evaluation = {
          evaluator_version: "unavailable",
          decision: "deny",
          code: "POLICY_EVALUATION_UNAVAILABLE",
          message: error && error.message ? error.message : "策略评估失败"
        };
      }

      const nextState = evaluation.decision === "allow_candidate" ? "pending_policy" : "rejected";
      const moved = globalThis.CLEA_TASK_TRANSITION(task, nextState, {
        source: "policy_evaluator",
        decision: evaluation.decision,
        code: evaluation.code
      });
      if (!moved || moved.ok !== true) {
        return {
          ...task,
          policy_evaluation: {
            evaluator_version: "unavailable",
            decision: "deny",
            code: "POLICY_STATE_TRANSITION_FAILED",
            message: moved && moved.error ? moved.error : "策略结果无法写入任务状态",
            evaluated_at: new Date().toISOString(),
            execution_allowed: false,
            requires_confirmation: true
          }
        };
      }

      const safeEvaluation = {
        ...evaluation,
        evaluated_at: new Date().toISOString(),
        execution_allowed: false,
        requires_confirmation: true
      };
      return {
        ...moved.task,
        policy_evaluation: safeEvaluation,
        error: evaluation.decision === "deny" ? evaluation.message : moved.task.error
      };
    });
  }

  globalThis.CLEA_POLICY_APPLY_TO_TASKS = applyPolicy;
})();
