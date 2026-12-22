(() => {
  const HOST_NAME = "com.junctioner.clea";
  const PROTOCOL = "CLEA-NM";
  const VERSION = 1;
  let requestCounter = 0;
  let powershellHostPort = null;
  let powershellHostConnectPromise = null;
  let powershellHostQueue = Promise.resolve();

  function nextRequestId() {
    requestCounter += 1;
    return "clea-" + Date.now().toString(36) + "-" + requestCounter.toString(36);
  }

  function makeMessage(messageType, requestId, payload = {}) {
    return {
      protocol: PROTOCOL,
      version: VERSION,
      message_type: messageType,
      request_id: requestId,
      payload
    };
  }

  function exchange(port, request, expectedType, timeoutMs) {
    return new Promise((resolve, reject) => {
      let settled = false;
      const cleanup = () => {
        clearTimeout(timer);
        port.onMessage.removeListener(onMessage);
        port.onDisconnect.removeListener(onDisconnect);
      };
      const finish = (error, value) => {
        if (settled) return;
        settled = true;
        cleanup();
        if (error) reject(error);
        else resolve(value);
      };
      const onMessage = response => {
        if (!response || Object.keys(response).sort().join(",") !==
            ["message_type", "payload", "protocol", "request_id", "version"].sort().join(",") ||
            response.protocol !== PROTOCOL ||
            response.version !== VERSION ||
            response.request_id !== request.request_id ||
            typeof response.message_type !== "string" ||
            !response.payload || typeof response.payload !== "object" ||
            Array.isArray(response.payload)) {
          finish(new Error("NATIVE_RESPONSE_INVALID"));
          return;
        }
        if (response.message_type === "host_error") {
          finish(new Error("NATIVE_HOST_" + (response.payload.code || "ERROR")));
          return;
        }
        if (response.message_type !== expectedType) {
          finish(new Error("NATIVE_RESPONSE_TYPE_INVALID"));
          return;
        }
        finish(null, response);
      };
      const onDisconnect = () => {
        const detail = browser.runtime.lastError?.message || "Native Host disconnected";
        finish(new Error("NATIVE_HOST_DISCONNECTED: " + detail));
      };
      const timer = setTimeout(() => finish(new Error("NATIVE_HOST_TIMEOUT")), timeoutMs);
      port.onMessage.addListener(onMessage);
      port.onDisconnect.addListener(onDisconnect);
      try {
        port.postMessage(request);
      } catch (error) {
        finish(new Error("NATIVE_SEND_FAILED: " + (error?.message || "unknown")));
      }
    });
  }


  async function connectGlobalPowerShellHost(runtime, extensionBuild, timeoutMs) {
    if (powershellHostPort) return powershellHostPort;
    if (powershellHostConnectPromise) return powershellHostConnectPromise;
    powershellHostConnectPromise = (async () => {
      const port = runtime.connectNative(HOST_NAME);
      try {
        const hello = await exchange(port, makeMessage("hello", nextRequestId(), {
          supported_versions: [VERSION],
          extension_build: extensionBuild,
          requested_capabilities: ["powershell_execution", "powershell_session_close"]
        }), "hello_ack", timeoutMs);
        const capabilities = hello.payload.capabilities;
        if (hello.payload.selected_version !== VERSION ||
            hello.payload.execution_enabled !== false ||
            !Array.isArray(capabilities) ||
            capabilities.length !== 2 ||
            !capabilities.includes("powershell_execution") ||
            !capabilities.includes("powershell_session_close")) {
          throw new Error("NATIVE_GLOBAL_POWERSHELL_HANDSHAKE_UNSAFE");
        }
        powershellHostPort = port;
        port.onDisconnect.addListener(() => {
          if (powershellHostPort === port) powershellHostPort = null;
        });
        return port;
      } catch (error) {
        try { port.disconnect(); } catch {}
        throw error;
      }
    })();
    try {
      return await powershellHostConnectPromise;
    } finally {
      powershellHostConnectPromise = null;
    }
  }

  function invalidateGlobalPowerShellHost(port) {
    if (powershellHostPort === port) powershellHostPort = null;
    try { port.disconnect(); } catch {}
  }

  function withGlobalPowerShellHost(runtime, extensionBuild, timeoutMs, operation) {
    const run = async () => {
      const port = await connectGlobalPowerShellHost(runtime, extensionBuild, timeoutMs);
      try {
        return await operation(port);
      } catch (error) {
        const message = String(error?.message || error || "");
        if (/NATIVE_HOST_TIMEOUT|NATIVE_HOST_DISCONNECTED|NATIVE_SEND_FAILED|NATIVE_RESPONSE_INVALID|NATIVE_RESPONSE_TYPE_INVALID/.test(message)) {
          invalidateGlobalPowerShellHost(port);
        }
        throw error;
      }
    };
    const pending = powershellHostQueue.then(run, run);
    powershellHostQueue = pending.catch(() => {});
    return pending;
  }

  async function check(runtime, extensionBuild, timeoutMs = 3000) {
    let port;
    try {
      port = runtime.connectNative(HOST_NAME);
    } catch (error) {
      return { connected: false, stage: "connect", error: error?.message || "NATIVE_CONNECT_FAILED" };
    }
    try {
      const helloId = nextRequestId();
      const hello = makeMessage("hello", helloId, {
        supported_versions: [VERSION],
        extension_build: extensionBuild,
        requested_capabilities: ["health_check"]
      });
      const helloAck = await exchange(port, hello, "hello_ack", timeoutMs);
      if (helloAck.payload.selected_version !== VERSION ||
          helloAck.payload.execution_enabled !== false ||
          !Array.isArray(helloAck.payload.capabilities) ||
          helloAck.payload.capabilities.length !== 1 ||
          helloAck.payload.capabilities[0] !== "health_check" ||
          typeof helloAck.payload.host_version !== "string" ||
          typeof helloAck.payload.host_instance_id !== "string") {
        throw new Error("NATIVE_HANDSHAKE_UNSAFE");
      }

      const pingId = nextRequestId();
      const ping = makeMessage("ping", pingId, { client_timestamp: Date.now() });
      const pong = await exchange(port, ping, "pong", timeoutMs);
      if (pong.payload.execution_enabled !== false ||
          typeof pong.payload.host_uptime_seconds !== "number" ||
          !Number.isFinite(pong.payload.host_uptime_seconds) ||
          pong.payload.host_uptime_seconds < 0) {
        throw new Error("NATIVE_HEALTH_CHECK_UNSAFE");
      }
      return {
        connected: true,
        host_version: helloAck.payload.host_version || "unknown",
        host_instance_id: helloAck.payload.host_instance_id || null,
        capabilities: helloAck.payload.capabilities,
        host_uptime_seconds: pong.payload.host_uptime_seconds,
        execution_enabled: false
      };
    } catch (error) {
      return { connected: false, stage: "handshake_or_ping", error: error?.message || "NATIVE_CHECK_FAILED" };
    } finally {
      try { port.disconnect(); } catch {}
    }
  }


  async function submitTask(runtime, extensionBuild, task, timeoutMs = 5000) {
    let port;
    try {
      port = runtime.connectNative(HOST_NAME);
    } catch (error) {
      return { accepted: false, stage: "connect", error: error?.message || "NATIVE_CONNECT_FAILED" };
    }
    try {
      const helloId = nextRequestId();
      const hello = makeMessage("hello", helloId, {
        supported_versions: [VERSION],
        extension_build: extensionBuild,
        requested_capabilities: ["health_check", "task_submit"]
      });
      const helloAck = await exchange(port, hello, "hello_ack", timeoutMs);
      const capabilities = helloAck.payload.capabilities;
      if (helloAck.payload.selected_version !== VERSION ||
          helloAck.payload.execution_enabled !== false ||
          !Array.isArray(capabilities) || capabilities.length !== 2 ||
          !capabilities.includes("health_check") || !capabilities.includes("task_submit")) {
        throw new Error("NATIVE_TASK_HANDSHAKE_UNSAFE");
      }

      const requestId = nextRequestId();
      const response = await exchange(
        port,
        makeMessage("task_submit", requestId, { task }),
        "task_ack",
        timeoutMs
      );
      const receipt = response.payload;
      if (receipt.accepted !== true || receipt.task_id !== task.task_id ||
          !["received"].includes(receipt.status) ||
          receipt.execution_enabled !== false ||
          typeof receipt.duplicate !== "boolean") {
        throw new Error("NATIVE_TASK_ACK_INVALID");
      }
      return { accepted: true, receipt };
    } catch (error) {
      return { accepted: false, stage: "handshake_or_submit", error: error?.message || "NATIVE_TASK_SUBMIT_FAILED" };
    } finally {
      try { port.disconnect(); } catch {}
    }
  }

  async function sha256TextHex(value) {
    if (typeof value !== "string" || !globalThis.crypto?.subtle || typeof TextEncoder !== "function") {
      throw new Error("NATIVE_REVIEW_HASH_UNAVAILABLE");
    }
    const digest = await globalThis.crypto.subtle.digest("SHA-256", new TextEncoder().encode(value));
    return Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, "0")).join("");
  }

  async function recordExtensionReviewApproval(runtime, extensionBuild, task, reviewerId, reviewedAtUtc, timeoutMs = 7000) {
    let port;
    try { port = runtime.connectNative(HOST_NAME); }
    catch (error) { return { recorded: false, stage: "connect", error: error?.message || "NATIVE_CONNECT_FAILED" }; }
    try {
      const script = task?.parameters?.script;
      if (!task || typeof task !== "object" || typeof task.task_id !== "string" ||
          task.protocol !== "CLEA" || task.version !== "1.0" ||
          task.task_type !== "command" || task.executor !== "powershell" ||
          task.action !== "run_script" || typeof script !== "string" || !script.trim() ||
          !task.metadata || task.metadata.source_kind !== "powershell_code_block" ||
          typeof reviewerId !== "string" || !reviewerId.trim() || reviewerId.length > 128 ||
          typeof reviewedAtUtc !== "string") {
        throw new Error("NATIVE_REVIEW_REQUEST_INVALID");
      }
      const hello = await exchange(port, makeMessage("hello", nextRequestId(), {
        supported_versions: [VERSION], extension_build: extensionBuild,
        requested_capabilities: ["task_submit", "extension_review_record"]
      }), "hello_ack", timeoutMs);
      const capabilities = hello.payload.capabilities;
      if (hello.payload.selected_version !== VERSION || hello.payload.execution_enabled !== false ||
          !Array.isArray(capabilities) || capabilities.length !== 2 ||
          !capabilities.includes("task_submit") || !capabilities.includes("extension_review_record")) {
        throw new Error("NATIVE_REVIEW_HANDSHAKE_UNSAFE");
      }
      const submitted = await exchange(port, makeMessage("task_submit", nextRequestId(), { task }), "task_ack", timeoutMs);
      const receipt = submitted.payload;
      if (receipt.accepted !== true || receipt.task_id !== task.task_id || receipt.status !== "received" ||
          receipt.execution_enabled !== false || !Number.isInteger(receipt.request_revision) ||
          receipt.request_revision < 1 || typeof receipt.task_digest !== "string" ||
          !/^[a-f0-9]{64}$/.test(receipt.task_digest)) {
        throw new Error("NATIVE_REVIEW_TASK_RECEIPT_INVALID");
      }
      const scriptSha256 = await sha256TextHex(script);
      const response = await exchange(port, makeMessage("extension_review_approve", nextRequestId(), {
        task_id: task.task_id,
        request_revision: receipt.request_revision,
        task_digest: receipt.task_digest,
        script_sha256: scriptSha256,
        reviewer_id: reviewerId,
        reviewed_at_utc: reviewedAtUtc
      }), "extension_review_ack", timeoutMs);
      const approval = response.payload;
      if (approval.recorded !== true || approval.task_id !== task.task_id ||
          approval.request_revision !== receipt.request_revision || approval.task_digest !== receipt.task_digest ||
          approval.script_sha256 !== scriptSha256 || typeof approval.reviewed_at_utc !== "string" ||
          approval.execution_started !== false || approval.execution_enabled !== false ||
          typeof approval.authorization_record_id !== "string" || !approval.authorization_record_id) {
        throw new Error("NATIVE_REVIEW_ACK_INVALID");
      }
      return { recorded: true, receipt: approval, task_receipt: receipt };
    } catch (error) {
      return { recorded: false, stage: "handshake_or_record", error: error?.message || "NATIVE_REVIEW_RECORD_FAILED" };
    } finally {
      try { port.disconnect(); } catch {}
    }
  }

  async function recordExecutionIntent(runtime, extensionBuild, task, reviewReceipt, reviewerId, requestedAtUtc, timeoutMs = 7000) {
    let port;
    try { port = runtime.connectNative(HOST_NAME); }
    catch (error) { return { recorded: false, stage: "connect", error: error?.message || "NATIVE_CONNECT_FAILED" }; }
    try {
      const script = task?.parameters?.script;
      if (!task || typeof task !== "object" || typeof task.task_id !== "string" ||
          task.protocol !== "CLEA" || task.version !== "1.0" ||
          task.task_type !== "command" || task.executor !== "powershell" ||
          task.action !== "run_script" || typeof script !== "string" || !script.trim() ||
          !task.metadata || task.metadata.source_kind !== "powershell_code_block" ||
          !reviewReceipt || reviewReceipt.recorded !== true ||
          reviewReceipt.task_id !== task.task_id ||
          !Number.isInteger(reviewReceipt.request_revision) || reviewReceipt.request_revision < 1 ||
          typeof reviewReceipt.task_digest !== "string" || !/^[a-f0-9]{64}$/.test(reviewReceipt.task_digest) ||
          typeof reviewReceipt.script_sha256 !== "string" || !/^[a-f0-9]{64}$/.test(reviewReceipt.script_sha256) ||
          typeof reviewReceipt.authorization_record_id !== "string" || !reviewReceipt.authorization_record_id ||
          typeof reviewerId !== "string" || !reviewerId.trim() || reviewerId.length > 128 ||
          typeof requestedAtUtc !== "string") {
        throw new Error("NATIVE_EXECUTION_INTENT_REQUEST_INVALID");
      }
      const actualScriptHash = await sha256TextHex(script);
      if (actualScriptHash !== reviewReceipt.script_sha256) {
        throw new Error("NATIVE_EXECUTION_INTENT_SCRIPT_HASH_MISMATCH");
      }
      const hello = await exchange(port, makeMessage("hello", nextRequestId(), {
        supported_versions: [VERSION], extension_build: extensionBuild,
        requested_capabilities: ["execution_intent_record"]
      }), "hello_ack", timeoutMs);
      const capabilities = hello.payload.capabilities;
      if (hello.payload.selected_version !== VERSION || hello.payload.execution_enabled !== false ||
          !Array.isArray(capabilities) || capabilities.length !== 1 ||
          capabilities[0] !== "execution_intent_record") {
        throw new Error("NATIVE_EXECUTION_INTENT_HANDSHAKE_UNSAFE");
      }
      const response = await exchange(port, makeMessage("execution_intent_request", nextRequestId(), {
        task_id: task.task_id,
        request_revision: reviewReceipt.request_revision,
        task_digest: reviewReceipt.task_digest,
        script_sha256: reviewReceipt.script_sha256,
        review_authorization_record_id: reviewReceipt.authorization_record_id,
        reviewer_id: reviewerId,
        requested_at_utc: requestedAtUtc
      }), "execution_intent_ack", timeoutMs);
      const receipt = response.payload;
      if (receipt.recorded !== true || receipt.task_id !== task.task_id ||
          receipt.request_revision !== reviewReceipt.request_revision ||
          receipt.task_digest !== reviewReceipt.task_digest ||
          receipt.script_sha256 !== reviewReceipt.script_sha256 ||
          receipt.review_authorization_record_id !== reviewReceipt.authorization_record_id ||
          typeof receipt.execution_intent_id !== "string" || !receipt.execution_intent_id ||
          receipt.execution_authorized !== false || receipt.execution_started !== false ||
          receipt.execution_enabled !== false) {
        throw new Error("NATIVE_EXECUTION_INTENT_ACK_INVALID");
      }
      return { recorded: true, receipt };
    } catch (error) {
      return { recorded: false, stage: "handshake_or_record", error: error?.message || "NATIVE_EXECUTION_INTENT_FAILED" };
    } finally {
      try { port.disconnect(); } catch {}
    }
  }

  async function executeDevelopmentPowerShell(runtime, extensionBuild, receipt, sessionContext = null, timeoutMs = 150000) {
    try {
      if (!receipt || typeof receipt.task_id !== "string" ||
          !Number.isInteger(receipt.request_revision) ||
          !/^[a-f0-9]{64}$/.test(receipt.task_digest || "") ||
          !/^[a-f0-9]{64}$/.test(receipt.script_sha256 || "") ||
          typeof receipt.review_authorization_record_id !== "string" ||
          typeof receipt.execution_intent_id !== "string") {
        throw new Error("NATIVE_EXECUTION_RECEIPT_INVALID");
      }
      if (sessionContext !== null && (!sessionContext || typeof sessionContext !== "object" ||
          Array.isArray(sessionContext) ||
          Object.keys(sessionContext).sort().join(",") !== "block_sequence,code_block_id,task_group_id" ||
          typeof sessionContext.task_group_id !== "string" ||
          !/^clea-ps-group-[A-Za-z0-9._-]{8,120}$/.test(sessionContext.task_group_id) ||
          typeof sessionContext.code_block_id !== "string" ||
          !/^clea-ps-block-[A-Za-z0-9._-]{8,120}$/.test(sessionContext.code_block_id) ||
          !Number.isInteger(sessionContext.block_sequence) || sessionContext.block_sequence < 0)) {
        throw new Error("NATIVE_SESSION_CONTEXT_INVALID");
      }

      return await withGlobalPowerShellHost(runtime, extensionBuild, timeoutMs, async port => {
        const response = await exchange(port, makeMessage("powershell_execution_request", nextRequestId(), {
          task_id: receipt.task_id,
          request_revision: receipt.request_revision,
          task_digest: receipt.task_digest,
          script_sha256: receipt.script_sha256,
          review_authorization_record_id: receipt.review_authorization_record_id,
          execution_intent_id: receipt.execution_intent_id,
          timeout_seconds: 30,
          ...(sessionContext ? { session_context: sessionContext } : {})
        }), "powershell_execution_result", timeoutMs);
        const result = response.payload;
        if (result.task_id !== receipt.task_id ||
            typeof result.attempt_id !== "string" ||
            !["completed", "failed", "timed_out"].includes(result.status) ||
            (result.exit_code !== null && !Number.isInteger(result.exit_code)) ||
            typeof result.stdout !== "string" || result.stdout.length > 24576 ||
            typeof result.stderr !== "string" || result.stderr.length > 24576 ||
            result.permit_kind !== "development_temporary" ||
            result.execution_verified !== true || result.execution_enabled !== false ||
            (sessionContext && (!result.session_context ||
              result.session_context.task_group_id !== sessionContext.task_group_id ||
              result.session_context.code_block_id !== sessionContext.code_block_id ||
              result.session_context.block_sequence !== sessionContext.block_sequence))) {
          throw new Error("NATIVE_EXECUTION_RESULT_INVALID");
        }
        return { executed: true, result };
      });
    } catch (error) {
      return { executed: false, stage: "handshake_or_execute",
        error: error?.message || "NATIVE_POWERSHELL_EXECUTION_FAILED" };
    }
  }

  async function queryTask(runtime, extensionBuild, taskId, timeoutMs = 5000) {
    let port;
    try {
      port = runtime.connectNative(HOST_NAME);
    } catch (error) {
      return { found: false, stage: "connect", error: error?.message || "NATIVE_CONNECT_FAILED" };
    }
    try {
      const helloId = nextRequestId();
      const helloAck = await exchange(port, makeMessage("hello", helloId, {
        supported_versions: [VERSION],
        extension_build: extensionBuild,
        requested_capabilities: ["task_query"]
      }), "hello_ack", timeoutMs);
      const capabilities = helloAck.payload.capabilities;
      if (helloAck.payload.selected_version !== VERSION ||
          helloAck.payload.execution_enabled !== false ||
          !Array.isArray(capabilities) || capabilities.length !== 1 ||
          capabilities[0] !== "task_query") {
        throw new Error("NATIVE_QUERY_HANDSHAKE_UNSAFE");
      }

      const requestId = nextRequestId();
      const response = await exchange(
        port,
        makeMessage("task_get", requestId, { task_id: taskId }),
        "task_query_ack",
        timeoutMs
      );
      const data = response.payload;
      if (data.task_id !== taskId || typeof data.found !== "boolean" ||
          data.execution_enabled !== false) {
        throw new Error("NATIVE_TASK_QUERY_INVALID");
      }
      if (data.found && (typeof data.status !== "string" ||
          typeof data.created_at !== "string" || typeof data.updated_at !== "string" ||
          typeof data.payload_sha256 !== "string" || data.result !== null)) {
        throw new Error("NATIVE_TASK_QUERY_INVALID");
      }
      return { found: data.found, task: data.found ? data : null, execution_enabled: false };
    } catch (error) {
      return { found: false, stage: "handshake_or_query", error: error?.message || "NATIVE_TASK_QUERY_FAILED" };
    } finally {
      try { port.disconnect(); } catch {}
    }
  }

  function canonicalJson(value) {
    if (value === null || typeof value === "boolean" || typeof value === "string") {
      return JSON.stringify(value);
    }
    if (typeof value === "number") {
      if (!Number.isFinite(value)) throw new Error("NATIVE_TASK_RESULT_INVALID_JSON");
      return JSON.stringify(value);
    }
    if (Array.isArray(value)) return "[" + value.map(canonicalJson).join(",") + "]";
    if (typeof value === "object") {
      const keys = Object.keys(value).sort();
      return "{" + keys.map(key => JSON.stringify(key) + ":" + canonicalJson(value[key])).join(",") + "}";
    }
    throw new Error("NATIVE_TASK_RESULT_INVALID_JSON");
  }

  async function sha256Hex(value) {
    if (!globalThis.crypto?.subtle || typeof TextEncoder !== "function") {
      throw new Error("NATIVE_TASK_RESULT_HASH_UNAVAILABLE");
    }
    const bytes = new TextEncoder().encode(canonicalJson(value));
    const digest = await globalThis.crypto.subtle.digest("SHA-256", bytes);
    return Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, "0")).join("");
  }

  async function queryTaskResult(runtime, extensionBuild, taskId, timeoutMs = 5000) {
    let port;
    try {
      port = runtime.connectNative(HOST_NAME);
    } catch (error) {
      return { found: false, stage: "connect", error: error?.message || "NATIVE_CONNECT_FAILED" };
    }
    try {
      const helloId = nextRequestId();
      const helloAck = await exchange(port, makeMessage("hello", helloId, {
        supported_versions: [VERSION],
        extension_build: extensionBuild,
        requested_capabilities: ["task_result_query"]
      }), "hello_ack", timeoutMs);
      const capabilities = helloAck.payload.capabilities;
      if (helloAck.payload.selected_version !== VERSION ||
          helloAck.payload.execution_enabled !== false ||
          !Array.isArray(capabilities) || capabilities.length !== 1 ||
          capabilities[0] !== "task_result_query") {
        throw new Error("NATIVE_RESULT_QUERY_HANDSHAKE_UNSAFE");
      }
      const response = await exchange(
        port,
        makeMessage("task_result_get", nextRequestId(), { task_id: taskId }),
        "task_result_query_ack",
        timeoutMs
      );
      const data = response.payload;
      if (data.task_id !== taskId || typeof data.found !== "boolean" ||
          data.execution_enabled !== false) {
        throw new Error("NATIVE_TASK_RESULT_QUERY_INVALID");
      }
      if (data.found) {
        const result = data.result;
        const resultKeys = result && Object.keys(result).sort().join(",");
        const legacyKeys = ["error", "execution_verified", "outcome", "output", "result_id", "source", "summary", "task_id"].sort().join(",");
        const currentKeys = ["error", "execution_verified", "outcome", "output", "result_id", "result_kind", "source", "summary", "task_id"].sort().join(",");
        if (!result || (resultKeys !== legacyKeys && resultKeys !== currentKeys) ||
            result.task_id !== taskId ||
            typeof result.result_id !== "string" ||
            !/^[A-Za-z0-9._-]{8,128}$/.test(result.result_id) ||
            !["completed", "failed", "partial"].includes(result.outcome) ||
            typeof result.summary !== "string" || !result.summary.trim() || result.summary.length > 1000 ||
            typeof result.output !== "string" || result.output.length > 32768 ||
            typeof result.error !== "string" || result.error.length > 2000 ||
            (result.result_kind !== undefined && !["report", "mock"].includes(result.result_kind)) ||
            result.source !== "host_internal" ||
            result.execution_verified !== false ||
            data.execution_verified !== false ||
            typeof data.result_sha256 !== "string" || !/^[a-f0-9]{64}$/.test(data.result_sha256) ||
            typeof data.recorded_at !== "string" || data.recorded_at.length > 64) {
          throw new Error("NATIVE_TASK_RESULT_QUERY_INVALID");
        }
        const actualHash = await sha256Hex(result);
        if (actualHash !== data.result_sha256) {
          throw new Error("NATIVE_TASK_RESULT_HASH_MISMATCH");
        }
      }
      return { found: data.found, task_id: taskId, result: data.result || null,
        result_sha256: data.result_sha256 || null, recorded_at: data.recorded_at || null,
        execution_verified: false, execution_enabled: false };
    } catch (error) {
      return { found: false, stage: "handshake_or_query", error: error?.message || "NATIVE_TASK_RESULT_QUERY_FAILED" };
    } finally {
      try { port.disconnect(); } catch {}
    }
  }

  async function queryPowerShellExecutionResult(runtime, extensionBuild, taskId, timeoutMs = 7000) {
    let port;
    try {
      if (typeof taskId !== "string" || !/^[A-Za-z0-9._-]{8,128}$/.test(taskId)) {
        throw new Error("NATIVE_EXECUTION_RESULT_QUERY_TASK_ID_INVALID");
      }
      port = runtime.connectNative(HOST_NAME);
      const hello = await exchange(port, makeMessage("hello", nextRequestId(), {
        supported_versions: [VERSION],
        extension_build: extensionBuild,
        requested_capabilities: ["powershell_execution_result_query"]
      }), "hello_ack", timeoutMs);
      const capabilities = hello.payload.capabilities;
      if (hello.payload.selected_version !== VERSION ||
          hello.payload.execution_enabled !== false ||
          !Array.isArray(capabilities) || capabilities.length !== 1 ||
          capabilities[0] !== "powershell_execution_result_query") {
        throw new Error("NATIVE_POWERSHELL_RESULT_QUERY_HANDSHAKE_UNSAFE");
      }
      const response = await exchange(
        port,
        makeMessage("powershell_execution_result_get", nextRequestId(), { task_id: taskId }),
        "powershell_execution_result_query_ack",
        timeoutMs
      );
      const data = response.payload;
      if (data.task_id !== taskId || typeof data.found !== "boolean" ||
          data.execution_enabled !== false) {
        throw new Error("NATIVE_POWERSHELL_RESULT_QUERY_INVALID");
      }
      if (!data.found) {
        return { found: false, task_id: taskId, execution_verified: false, execution_enabled: false };
      }
      const result = data.result;
      const expectedKeys = [
        "attempt_id", "duration_ms", "execution_enabled", "execution_intent_id",
        "execution_verified", "exit_code", "finished_at_utc", "outcome_unknown",
        "permit_kind", "request_revision", "review_authorization_record_id",
        "script_sha256", "started_at_utc", "status", "stderr", "stdout",
        "task_digest", "task_id"
      ].sort().join(",");
      if (!result || Object.keys(result).sort().join(",") !== expectedKeys ||
          result.task_id !== taskId ||
          typeof result.attempt_id !== "string" || !result.attempt_id ||
          typeof result.execution_intent_id !== "string" || !result.execution_intent_id ||
          !Number.isInteger(result.request_revision) || result.request_revision < 1 ||
          typeof result.review_authorization_record_id !== "string" ||
          !/^[a-f0-9]{64}$/.test(result.task_digest || "") ||
          !/^[a-f0-9]{64}$/.test(result.script_sha256 || "") ||
          !["running", "completed", "failed", "timed_out", "unknown"].includes(result.status) ||
          typeof result.outcome_unknown !== "boolean" ||
          (result.exit_code !== null && !Number.isInteger(result.exit_code)) ||
          typeof result.stdout !== "string" || result.stdout.length > 32768 ||
          typeof result.stderr !== "string" || result.stderr.length > 32768 ||
          (result.duration_ms !== null && (!Number.isInteger(result.duration_ms) || result.duration_ms < 0)) ||
          typeof result.started_at_utc !== "string" ||
          (result.finished_at_utc !== null && typeof result.finished_at_utc !== "string") ||
          result.permit_kind !== "development_temporary" ||
          typeof result.execution_verified !== "boolean" ||
          data.execution_verified !== result.execution_verified ||
          result.execution_enabled !== false ||
          (result.status === "unknown" && (!result.outcome_unknown || result.execution_verified)) ||
          (["completed", "failed", "timed_out"].includes(result.status) &&
            (result.outcome_unknown || !result.execution_verified))) {
        throw new Error("NATIVE_POWERSHELL_RESULT_QUERY_INVALID");
      }
      return {
        found: true, task_id: taskId, result,
        execution_verified: result.execution_verified,
        execution_enabled: false
      };
    } catch (error) {
      return { found: false, stage: "handshake_or_query",
        error: error?.message || "NATIVE_POWERSHELL_RESULT_QUERY_FAILED" };
    } finally {
      if (port) {
        try { port.disconnect(); } catch {}
      }
    }
  }

  async function closePowerShellGroupSession(runtime, extensionBuild, taskGroupId, reason = "task_group_completed", timeoutMs = 7000) {
    try {
      if (typeof taskGroupId !== "string" || !/^clea-ps-group-[A-Za-z0-9._-]{8,120}$/.test(taskGroupId) ||
          !["task_group_completed", "execution_failed", "task_group_cancelled"].includes(reason)) {
        throw new Error("NATIVE_SESSION_CLOSE_REQUEST_INVALID");
      }
      // Check inside the same FIFO as execution: a close queued immediately
      // after the first execution must observe the Port created by that call.
      const run = async () => {
        if (!powershellHostPort && !powershellHostConnectPromise) {
          return { closed: true, task_group_id: taskGroupId, reason,
            session_scope: "global", host_connected: false };
        }
        const port = await connectGlobalPowerShellHost(runtime, extensionBuild, timeoutMs);
        try {
          const response = await exchange(port, makeMessage("powershell_session_close", nextRequestId(), {
            task_group_id: taskGroupId, reason
          }), "powershell_session_close_ack", timeoutMs);
          const payload = response.payload;
          if (payload.task_group_id !== taskGroupId || payload.reason !== reason ||
              typeof payload.closed !== "boolean" || payload.execution_enabled !== false) {
            throw new Error("NATIVE_SESSION_CLOSE_ACK_INVALID");
          }
          return { closed: payload.closed, task_group_id: taskGroupId, reason, session_scope: "global" };
        } catch (error) {
          const message = String(error?.message || error || "");
          if (/NATIVE_HOST_TIMEOUT|NATIVE_HOST_DISCONNECTED|NATIVE_SEND_FAILED|NATIVE_RESPONSE_INVALID|NATIVE_RESPONSE_TYPE_INVALID/.test(message)) {
            invalidateGlobalPowerShellHost(port);
          }
          throw error;
        }
      };
      const pending = powershellHostQueue.then(run, run);
      powershellHostQueue = pending.catch(() => {});
      return await pending;
    } catch (error) {
      return { closed: false, stage: "handshake_or_close", error: error?.message || "NATIVE_SESSION_CLOSE_FAILED" };
    }
  }

  globalThis.CLEA_NATIVE_MESSAGING = Object.freeze({ HOST_NAME, check, submitTask, recordExtensionReviewApproval, recordExecutionIntent, executeDevelopmentPowerShell, closePowerShellGroupSession, queryTask, queryTaskResult, queryPowerShellExecutionResult });
})();
