(() => {
  const HOST_NAME = "com.junctioner.clea";
  const HOST_IDENTITY_STORAGE_KEY = "clea.hostSessionIdentity";
  const PROTOCOL = "CLEA-NM";
  const VERSION = 1;
  let requestCounter = 0;
  const powershellGroupPorts = new Map();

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

  const portStates = new WeakMap();
  const ALL_CAPABILITIES = [
    "health_check", "task_submit", "task_query", "task_result_query",
    "extension_review_record", "execution_intent_record",
    "powershell_execution", "powershell_execution_result_query",
    "powershell_session_close"
  ];
  let sharedPort = null;
  let sharedPortPromise = null;
  let lastHostInstanceId = null;
  let hostGeneration = 0;
  let hostIdentityHydrated = false;
  let hostIdentityHydrationPromise = null;

  async function hydrateHostIdentity() {
    if (hostIdentityHydrated) return;
    if (hostIdentityHydrationPromise) return hostIdentityHydrationPromise;
    hostIdentityHydrationPromise = (async () => {
      try {
        const stored = await browser.storage?.local?.get?.([
          HOST_IDENTITY_STORAGE_KEY, "clea.hostSessionState"
        ]);
        const identity = stored?.[HOST_IDENTITY_STORAGE_KEY] || stored?.clea?.hostSessionIdentity;
        const fallback = stored?.["clea.hostSessionState"];
        const isValidIdentity = candidate =>
          candidate && typeof candidate === "object" &&
          typeof candidate.host_instance_id === "string" &&
          candidate.host_instance_id.length > 0 &&
          Number.isSafeInteger(candidate.generation) && candidate.generation >= 1;
        // Prefer the dedicated durable identity, but do not let a malformed or
        // partially-written value mask the last known-good sidebar snapshot.
        const candidate = isValidIdentity(identity) ? identity :
          (isValidIdentity(fallback) ? fallback : null);
        if (candidate) {
          lastHostInstanceId = candidate.host_instance_id;
          hostGeneration = candidate.generation;
        }
      } catch {
        // Storage may be unavailable in isolated tests or during browser shutdown.
        // The current Host handshake remains authoritative; no command is replayed.
      } finally {
        hostIdentityHydrated = true;
      }
    })();
    return hostIdentityHydrationPromise;
  }

  async function persistHostIdentity() {
    try {
      await browser.storage?.local?.set?.({
        [HOST_IDENTITY_STORAGE_KEY]: {
          host_instance_id: lastHostInstanceId,
          generation: hostGeneration,
          updated_at: new Date().toISOString()
        }
      });
    } catch {
      // Keep the live session functional if durable diagnostics cannot be written.
    }
  }
  let hostSessionState = Object.freeze({
    connected: false, host_instance_id: null, host_version: null,
    generation: 0, powershell_context_preserved: null
  });
  const hostSessionListeners = new Set();

  function publishHostSession(event) {
    for (const listener of Array.from(hostSessionListeners)) {
      try { listener(Object.freeze({ ...event })); } catch {}
    }
  }

  function getHostSessionState() {
    return { ...hostSessionState };
  }

  function onHostSessionChanged(listener) {
    if (typeof listener !== "function") throw new TypeError("HOST_SESSION_LISTENER_INVALID");
    hostSessionListeners.add(listener);
    return () => hostSessionListeners.delete(listener);
  }

  function getPortState(port) {
    let state = portStates.get(port);
    if (state) return state;
    state = { pending: new Map(), handshaken: false, closed: false,
      hostVersion: null, hostInstanceId: null, capabilities: [] };
    portStates.set(port, state);
    port.onMessage.addListener(response => {
      if (!response || typeof response.request_id !== "string") return;
      const pending = state.pending.get(response.request_id);
      if (!pending) return;
      if (Object.keys(response).sort().join(",") !==
          ["message_type", "payload", "protocol", "request_id", "version"].sort().join(",") ||
          response.protocol !== PROTOCOL || response.version !== VERSION ||
          typeof response.message_type !== "string" ||
          !response.payload || typeof response.payload !== "object" ||
          Array.isArray(response.payload)) {
        pending.finish(new Error("NATIVE_RESPONSE_INVALID"));
        return;
      }
      if (response.message_type === "host_error") {
        pending.finish(new Error("NATIVE_HOST_" + (response.payload.code || "ERROR")));
        return;
      }
      if (response.message_type !== pending.expectedType) {
        pending.finish(new Error("NATIVE_RESPONSE_TYPE_INVALID"));
        return;
      }
      pending.finish(null, response);
    });
    port.onDisconnect.addListener(() => {
      state.closed = true;
      const detail = browser.runtime.lastError?.message || "Native Host disconnected";
      for (const pending of Array.from(state.pending.values())) {
        pending.finish(new Error("NATIVE_HOST_DISCONNECTED: " + detail));
      }
      if (sharedPort === port) {
        sharedPort = null;
        powershellGroupPorts.clear();
        hostSessionState = Object.freeze({
          ...hostSessionState, connected: false, powershell_context_preserved: null
        });
        publishHostSession({
          type: "host_disconnected", ...getHostSessionState(),
          reason: "native_host_disconnected"
        });
      }
    });
    return state;
  }

  function exchange(port, request, expectedType, timeoutMs) {
    const state = getPortState(port);
    if (state.closed) return Promise.reject(new Error("NATIVE_HOST_DISCONNECTED"));
    // The first hello negotiates the complete capability set. Later helpers keep
    // their local capability contract without attempting a second Host handshake.
    if (request.message_type === "hello" && state.handshaken) {
      const requested = request.payload?.requested_capabilities;
      if (!Array.isArray(requested) || requested.some(item => !state.capabilities.includes(item))) {
        return Promise.reject(new Error("NATIVE_CAPABILITY_NOT_NEGOTIATED"));
      }
      return Promise.resolve({
        protocol: PROTOCOL, version: VERSION, message_type: "hello_ack",
        request_id: request.request_id,
        payload: {
          selected_version: VERSION, host_version: state.hostVersion,
          host_instance_id: state.hostInstanceId, capabilities: requested.slice(),
          execution_enabled: false
        }
      });
    }
    return new Promise((resolve, reject) => {
      let settled = false;
      const finish = (error, value) => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        state.pending.delete(request.request_id);
        if (error) reject(error);
        else resolve(value);
      };
      const timer = setTimeout(() => finish(new Error("NATIVE_HOST_TIMEOUT")), timeoutMs);
      state.pending.set(request.request_id, { expectedType, finish });
      try {
        port.postMessage(request);
      } catch (error) {
        finish(new Error("NATIVE_SEND_FAILED: " + (error?.message || "unknown")));
      }
    });
  }

  async function getSharedPort(runtime, extensionBuild, timeoutMs = 7000) {
    // Restore the last observed Host identity before comparing the next handshake.
    // This preserves generation continuity across Firefox background restarts.
    await hydrateHostIdentity();
    // While the first connection is handshaking, every concurrent caller must
    // await that same promise rather than sending a second hello prematurely.
    if (sharedPortPromise) return sharedPortPromise;
    if (sharedPort && !getPortState(sharedPort).closed) return sharedPort;
    sharedPortPromise = (async () => {
      let port;
      try {
        port = runtime.connectNative(HOST_NAME);
        sharedPort = port;
        const state = getPortState(port);
        const hello = await exchange(port, makeMessage("hello", nextRequestId(), {
          supported_versions: [VERSION], extension_build: extensionBuild,
          requested_capabilities: ALL_CAPABILITIES
        }), "hello_ack", timeoutMs);
        const capabilities = hello.payload.capabilities;
        if (hello.payload.selected_version !== VERSION ||
            hello.payload.execution_enabled !== false ||
            !Array.isArray(capabilities) ||
            capabilities.length !== ALL_CAPABILITIES.length ||
            !ALL_CAPABILITIES.every(name => capabilities.includes(name)) ||
            typeof hello.payload.host_version !== "string" ||
            typeof hello.payload.host_instance_id !== "string" ||
            hello.payload.host_instance_id.trim().length === 0) {
          throw new Error("NATIVE_HANDSHAKE_UNSAFE");
        }
        state.hostVersion = hello.payload.host_version;
        state.hostInstanceId = hello.payload.host_instance_id;
        state.capabilities = capabilities.slice();
        state.handshaken = true;

        const previousHostInstanceId = lastHostInstanceId;
        const hostChanged = previousHostInstanceId !== null &&
          previousHostInstanceId !== state.hostInstanceId;
        if (previousHostInstanceId === null || hostChanged) hostGeneration += 1;
        lastHostInstanceId = state.hostInstanceId;
        await persistHostIdentity();
        hostSessionState = Object.freeze({
          connected: true,
          host_instance_id: state.hostInstanceId,
          host_version: state.hostVersion,
          generation: hostGeneration,
          powershell_context_preserved: previousHostInstanceId === null
            ? null : !hostChanged
        });
        if (hostChanged) {
          // Cached task-group ports belong to the previous Host generation.
          // Never let a later block reuse them after a Host restart.
          powershellGroupPorts.clear();
          publishHostSession({
            type: "host_generation_changed",
            previous_host_instance_id: previousHostInstanceId,
            ...getHostSessionState(),
            powershell_context_preserved: false,
            reason: "native_host_instance_changed"
          });
        } else if (previousHostInstanceId === null) {
          publishHostSession({ type: "host_connected", ...getHostSessionState() });
        }
        return port;
      } catch (error) {
        if (port) {
          if (sharedPort === port) sharedPort = null;
          try { port.disconnect(); } catch {}
        }
        throw error;
      }
    })();
    try {
      return await sharedPortPromise;
    } finally {
      sharedPortPromise = null;
    }
  }

  async function check(runtime, extensionBuild, timeoutMs = 3000) {
    let port;
    try {
      port = await getSharedPort(runtime, extensionBuild, timeoutMs);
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
        host_session: getHostSessionState(),
        capabilities: helloAck.payload.capabilities,
        host_uptime_seconds: pong.payload.host_uptime_seconds,
        execution_enabled: false
      };
    } catch (error) {
      return { connected: false, stage: "handshake_or_ping", error: error?.message || "NATIVE_CHECK_FAILED" };
    } finally {
      
    }
  }


  async function submitTask(runtime, extensionBuild, task, timeoutMs = 5000) {
    let port;
    try {
      port = await getSharedPort(runtime, extensionBuild, timeoutMs);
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
    try { port = await getSharedPort(runtime, extensionBuild, timeoutMs); }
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
      
    }
  }

  async function recordExecutionIntent(runtime, extensionBuild, task, reviewReceipt, reviewerId, requestedAtUtc, timeoutMs = 7000) {
    let port;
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
      port = await getSharedPort(runtime, extensionBuild, timeoutMs);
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
      
    }
  }

  async function executeDevelopmentPowerShell(runtime, extensionBuild, receipt, sessionContext = null, timeoutMs = 150000) {
    let port;
    let ownsPort = false;
    const groupId = sessionContext?.task_group_id || null;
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

      if (groupId && powershellGroupPorts.has(groupId)) {
        port = powershellGroupPorts.get(groupId);
      } else {
        port = await getSharedPort(runtime, extensionBuild, timeoutMs);
        ownsPort = true;
        const requested = groupId
          ? ["powershell_execution", "powershell_session_close"]
          : ["powershell_execution"];
        const hello = await exchange(port, makeMessage("hello", nextRequestId(), {
          supported_versions: [VERSION], extension_build: extensionBuild,
          requested_capabilities: requested
        }), "hello_ack", timeoutMs);
        const capabilities = hello.payload.capabilities;
        if (hello.payload.selected_version !== VERSION || hello.payload.execution_enabled !== false ||
            !Array.isArray(capabilities) || capabilities.length !== requested.length ||
            !requested.every(name => capabilities.includes(name))) {
          throw new Error("NATIVE_EXECUTION_HANDSHAKE_UNSAFE");
        }
        if (groupId) {
          powershellGroupPorts.set(groupId, port);
          port.onDisconnect.addListener(() => {
            if (powershellGroupPorts.get(groupId) === port) powershellGroupPorts.delete(groupId);
          });
        }
      }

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
      return {
        executed: true, result,
        host_session: getHostSessionState()
      };
    } catch (error) {
      if (groupId && port && powershellGroupPorts.get(groupId) === port) powershellGroupPorts.delete(groupId);
      /* Keep the global Native Host connection alive after command errors. */
      return {
        executed: false, stage: "handshake_or_execute",
        error: error?.message || "NATIVE_POWERSHELL_EXECUTION_FAILED",
        host_session: getHostSessionState()
      };
    } finally {
      /* The global Native Host connection outlives individual commands. */
    }
  }

  async function queryTask(runtime, extensionBuild, taskId, timeoutMs = 5000) {
    let port;
    try {
      port = await getSharedPort(runtime, extensionBuild, timeoutMs);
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
      port = await getSharedPort(runtime, extensionBuild, timeoutMs);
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
      
    }
  }

  async function queryPowerShellExecutionResult(runtime, extensionBuild, taskId, timeoutMs = 7000) {
    let port;
    try {
      if (typeof taskId !== "string" || !/^[A-Za-z0-9._-]{8,128}$/.test(taskId)) {
        throw new Error("NATIVE_EXECUTION_RESULT_QUERY_TASK_ID_INVALID");
      }
      port = await getSharedPort(runtime, extensionBuild, timeoutMs);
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
        "execution_verified", "exit_code", "finished_at_utc", "outcome_unknown", "queue_release_safe",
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
          typeof result.queue_release_safe !== "boolean" ||
          (result.status !== "unknown" && result.queue_release_safe) ||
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
        
      }
    }
  }

  async function closePowerShellGroupSession(runtime, extensionBuild, taskGroupId, reason = "task_group_completed", timeoutMs = 7000) {
    let port;
    let reusedGroupPort = false;
    try {
      if (typeof taskGroupId !== "string" || !/^clea-ps-group-[A-Za-z0-9._-]{8,120}$/.test(taskGroupId) ||
          !["task_group_completed", "execution_failed", "task_group_cancelled"].includes(reason)) {
        throw new Error("NATIVE_SESSION_CLOSE_REQUEST_INVALID");
      }
      if (powershellGroupPorts.has(taskGroupId)) {
        port = powershellGroupPorts.get(taskGroupId);
        reusedGroupPort = true;
      } else {
        port = await getSharedPort(runtime, extensionBuild, timeoutMs);
        const hello = await exchange(port, makeMessage("hello", nextRequestId(), {
          supported_versions: [VERSION], extension_build: extensionBuild,
          requested_capabilities: ["powershell_session_close"]
        }), "hello_ack", timeoutMs);
        if (hello.payload.selected_version !== VERSION || hello.payload.execution_enabled !== false ||
            !Array.isArray(hello.payload.capabilities) || hello.payload.capabilities.length !== 1 ||
            hello.payload.capabilities[0] !== "powershell_session_close") {
          throw new Error("NATIVE_SESSION_CLOSE_HANDSHAKE_UNSAFE");
        }
      }
      const response = await exchange(port, makeMessage("powershell_session_close", nextRequestId(), {
        task_group_id: taskGroupId, reason
      }), "powershell_session_close_ack", timeoutMs);
      const payload = response.payload;
      if (payload.task_group_id !== taskGroupId || payload.reason !== reason ||
          typeof payload.closed !== "boolean" || payload.execution_enabled !== false) {
        throw new Error("NATIVE_SESSION_CLOSE_ACK_INVALID");
      }
      powershellGroupPorts.delete(taskGroupId);
      
      return { closed: payload.closed, task_group_id: taskGroupId, reason };
    } catch (error) {
      /* Do not tear down the shared Host when one group-close call fails. */
      return { closed: false, stage: "handshake_or_close", error: error?.message || "NATIVE_SESSION_CLOSE_FAILED" };
    }
  }

  globalThis.CLEA_NATIVE_MESSAGING = Object.freeze({
    HOST_NAME, check, submitTask, recordExtensionReviewApproval, recordExecutionIntent,
    executeDevelopmentPowerShell, closePowerShellGroupSession, queryTask, queryTaskResult,
    queryPowerShellExecutionResult, getHostSessionState, onHostSessionChanged
  });
})();
