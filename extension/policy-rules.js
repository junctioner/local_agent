(() => {
  // M2.3.1 defines a policy catalog only. No policy decision or execution is performed.
  const rules = {
    policy_version: "1.0",
    mode: "deny_by_default",
    execution_enabled: false,
    default_decision: "deny",
    confirmation: {
      required_for_all_tasks: true,
      protocol_field_can_override: false
    },
    limits: {
      max_timeout_seconds: 60,
      max_output_bytes: 1048576,
      max_concurrent_tasks: 1,
      allow_elevation: false,
      allow_shell_interpretation: false,
      allow_network_access: false
    },
    filesystem: {
      authorized_roots: [],
      path_traversal: "deny",
      symlinks: "deny_until_explicitly_supported",
      overwrite: "deny",
      delete: "deny"
    },
    executors: {
      git: {
        enabled: false,
        purpose: "候选只读 Git 操作；执行总开关关闭期间不可运行",
        candidate_actions: {
          status: {
            risk: "low",
            description: "读取工作区状态",
            parameters: {
              working_directory: { type: "path", required: true }
            }
          },
          diff: {
            risk: "low",
            description: "读取工作区差异；不允许写入或应用差异",
            parameters: {
              working_directory: { type: "path", required: true }
            }
          },
          log: {
            risk: "low",
            description: "读取提交历史",
            parameters: {
              working_directory: { type: "path", required: true },
              max_count: { type: "integer", required: false, minimum: 1, maximum: 100, default: 20 }
            }
          },
          branch_list: {
            risk: "low",
            description: "读取本地分支列表",
            parameters: {
              working_directory: { type: "path", required: true }
            }
          }
        }
      },
      data: {
        enabled: false,
        purpose: "候选本地数据只读检查；授权目录未配置前不可运行",
        candidate_actions: {
          json_validate: {
            risk: "low",
            description: "读取并校验授权目录中的 JSON 文件",
            parameters: {
              file_path: { type: "path", required: true }
            }
          },
          csv_inspect: {
            risk: "low",
            description: "读取并概览授权目录中的 CSV 文件",
            parameters: {
              file_path: { type: "path", required: true },
              max_rows: { type: "integer", required: false, minimum: 1, maximum: 1000, default: 100 }
            }
          }
        }
      },
      file: {
        enabled: false,
        candidate_actions: {}
      },
      python: {
        enabled: false,
        candidate_actions: {}
      },
      powershell: {
        enabled: false,
        candidate_actions: {}
      },
      workflow: {
        enabled: false,
        candidate_actions: {}
      }
    }
  };

  function deepFreeze(value) {
    if (!value && typeof value !== "object") return value;
    Object.freeze(value);
    Object.keys(value).forEach(key => {
      const child = value[key];
      if (child && typeof child === "object" && !Object.isFrozen(child)) deepFreeze(child);
    });
    return value;
  }

  globalThis.CLEA_POLICY_RULES = deepFreeze(rules);
})();
