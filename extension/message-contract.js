(() => {
  const VERSION = 1;
  const TYPES = Object.freeze({
    RESPONSE_UPSERT: "CLEA_RESPONSE_UPSERT",
    DIAGNOSTIC_SNAPSHOT_UPSERT: "CLEA_DIAGNOSTIC_SNAPSHOT_UPSERT",
    BACKGROUND_PING: "CLEA_BACKGROUND_PING",
    ACTIVE_TAB_PING: "CLEA_ACTIVE_TAB_PING",
    NATIVE_HOST_CHECK: "CLEA_NATIVE_HOST_CHECK",
    TASK_REVIEW: "CLEA_TASK_REVIEW",
    TASK_SCRIPT_UPDATE: "CLEA_TASK_SCRIPT_UPDATE",
    TASK_EXECUTION_AUTHORIZE: "CLEA_TASK_EXECUTION_AUTHORIZE",
    NATIVE_TASK_SUBMIT: "CLEA_NATIVE_TASK_SUBMIT",
    NATIVE_TASK_QUERY: "CLEA_NATIVE_TASK_QUERY",
    NATIVE_TASK_RESULT_QUERY: "CLEA_NATIVE_TASK_RESULT_QUERY",
    NATIVE_POWERSHELL_EXECUTION_RESULT_QUERY: "CLEA_NATIVE_POWERSHELL_EXECUTION_RESULT_QUERY",
    CONTENT_PING: "CLEA_CONTENT_PING",
    CONTENT_DRAFT_INSERT: "CLEA_CONTENT_DRAFT_INSERT",
    COMPOSER_FILL: "CLEA_COMPOSER_FILL",
    DRAFT_PREPARE: "CLEA_DRAFT_PREPARE"
  });
  const allowedTypes = new Set(Object.values(TYPES));

  function request(type, payload = {}) {
    if (!allowedTypes.has(type)) throw new TypeError("CLEA message type is not allowed");
    return {
      version: VERSION,
      type,
      request_id: "clea-" + Date.now().toString(36) + "-" +
        Math.random().toString(36).slice(2, 10),
      payload
    };
  }

  function isRequest(value, expectedType) {
    if (!value || typeof value !== "object" || Array.isArray(value)) return false;
    if (value.version !== VERSION || !allowedTypes.has(value.type)) return false;
    if (expectedType && value.type !== expectedType) return false;
    if (typeof value.request_id !== "string" ||
        value.request_id.length < 8 || value.request_id.length > 128) return false;
    if (value.payload !== undefined &&
        (!value.payload || typeof value.payload !== "object" || Array.isArray(value.payload))) {
      return false;
    }
    return true;
  }

  function success(requestMessage, data = {}) {
    return {
      version: VERSION,
      type: "CLEA_MESSAGE_RESULT",
      request_id: requestMessage.request_id,
      request_type: requestMessage.type,
      ok: true,
      data
    };
  }

  function failure(requestMessage, code, message, details = {}) {
    return {
      version: VERSION,
      type: "CLEA_MESSAGE_RESULT",
      request_id: requestMessage.request_id,
      request_type: requestMessage.type,
      ok: false,
      error: { code, message, ...details }
    };
  }

  globalThis.CLEA_MESSAGE_CONTRACT = Object.freeze({
    VERSION,
    TYPES,
    request,
    isRequest,
    success,
    failure
  });
})();
