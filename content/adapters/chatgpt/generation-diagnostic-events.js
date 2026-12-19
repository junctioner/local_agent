(() => {
  const MAX_EVENTS = 200;
  const MAX_EVENTS_PER_RESPONSE = 40;
  const MAX_ATTRIBUTE_LENGTH = 160;
  const MAX_ANCESTOR_DEPTH = 8;
  const MAX_TIMELINE_RESPONSES = 50;
  const MAX_CONTENT_CHANGES_PER_RESPONSE = 40;
  const CORRELATION_WINDOW_MS = 10000;
  const ALLOWED_EVENT_KINDS = new Set([
    "observer_attached", "initial_snapshot", "dom_child_list_changed",
    "dom_attribute_changed", "response_content_fingerprint_changed",
    "response_identity_changed", "related_control_snapshot",
    "response_detached", "response_reattached", "observer_disconnected",
    "diagnostic_overflow", "chatgpt_generation_state_snapshot", "chatgpt_generation_state_changed"
  ]);
  const ALLOWED_SOURCES = new Set([
    "mutation_observer", "initial_snapshot", "rescan", "lifecycle", "content_ping"
  ]);
  const ALLOWED_RELATIONS = new Set([
    "response", "response_ancestor", "response_action_region", "page"
  ]);
  const ALLOWED_ATTRIBUTES = new Set([
    "data-testid", "data-state", "data-status", "data-is-streaming", "data-dil-response", "data-dil-message-id",
    "aria-busy", "aria-live", "aria-label", "aria-disabled",
    "disabled", "role", "type"
  ]);
  const ALLOWED_CONTROL_ATTRIBUTES = new Set([
    "data-testid", "data-state", "data-status", "aria-disabled", "disabled", "role", "type"
  ]);
  const state = {
    sessionId: "page-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 10),
    sequence: 0,
    events: [],
    discarded: 0,
    noOpAttributesDropped: 0,
    dedupe: new Set(),
    timelines: new Map()
  };

  function boundedString(value, limit = MAX_ATTRIBUTE_LENGTH) {
    if (typeof value !== "string") return null;
    return value.replace(/[\u0000-\u001f\u007f]/g, " ").slice(0, limit);
  }

  function sanitizeElement(element) {
    if (!element || typeof element !== "object") return null;
    const attributes = {};
    const source = element.attributes && typeof element.attributes === "object" ? element.attributes : {};
    for (const name of Object.keys(source)) {
      if (!ALLOWED_ATTRIBUTES.has(name)) continue;
      const value = boundedString(source[name]);
      if (value !== null) attributes[name] = value;
    }
    const tag = boundedString(element.tag, 24);
    if (!tag) return null;
    return { tag: tag.toUpperCase(), attributes };
  }

  function sanitizeScope(scope) {
    if (!scope || !ALLOWED_RELATIONS.has(scope.relation)) return null;
    const depth = Number.isInteger(scope.depth) ? Math.max(0, Math.min(MAX_ANCESTOR_DEPTH, scope.depth)) : 0;
    return { relation: scope.relation, depth, element: sanitizeElement(scope.element) };
  }

  function sanitizeChange(change) {
    if (!change || typeof change !== "object") return {};
    const result = {};
    if (typeof change.attribute_name === "string" && ALLOWED_ATTRIBUTES.has(change.attribute_name)) {
      result.attribute_name = change.attribute_name;
      result.old_value = boundedString(change.old_value);
      result.new_value = boundedString(change.new_value);
    }
    for (const key of ["added_element_count", "removed_element_count"]) {
      if (Number.isInteger(change[key]) && change[key] >= 0) result[key] = Math.min(change[key], 1000);
    }
    for (const key of ["previous_state", "current_state"]) {
      if (["generating", "waiting_for_user", "unknown", "conflict"].includes(change[key]) ||
          (key === "previous_state" && change[key] === null)) result[key] = change[key];
    }
    for (const key of ["stop_button_present", "voice_button_present"]) {
      if (typeof change[key] === "boolean") result[key] = change[key];
    }
    if (Number.isInteger(change.control_count) && change.control_count >= 0) {
      result.control_count = Math.min(change.control_count, 1000);
    }
    if (Array.isArray(change.controls)) {
      const controls = change.controls.slice(0, 20).map(control => {
        if (!control || typeof control !== "object") return null;
        const tag = boundedString(control.tag, 24);
        if (!tag) return null;
        const attributes = {};
        const source = control.attributes && typeof control.attributes === "object"
          ? control.attributes : {};
        for (const name of Object.keys(source)) {
          if (!ALLOWED_CONTROL_ATTRIBUTES.has(name)) continue;
          const value = boundedString(source[name]);
          if (value !== null) attributes[name] = value;
        }
        return { tag: tag.toUpperCase(), attributes };
      }).filter(Boolean);
      result.controls = controls;
      result.controls_truncated = change.controls_truncated === true || change.controls.length > 20;
    }
    return result;
  }

  function cloneEvent(event) {
    const change = { ...event.change };
    if (Array.isArray(event.change.controls)) {
      change.controls = event.change.controls.map(control => ({
        ...control,
        attributes: { ...control.attributes }
      }));
    }
    return {
      ...event,
      scope: {
        ...event.scope,
        element: event.scope.element
          ? { ...event.scope.element, attributes: { ...event.scope.element.attributes } }
          : null
      },
      change
    };
  }

  function updateTimeline(event) {
    if (!event.response_id) return;
    let timeline = state.timelines.get(event.response_id);
    if (!timeline) {
      timeline = {
        response_id: event.response_id,
        conversation_id: event.conversation_id,
        first_seen_at: event.captured_at,
        first_content_change_at: null,
        last_content_change_at: null,
        content_change_count: 0,
        content_change_timestamps: [],
        last_activity_at: event.captured_at,
        detached_at: null,
        reattached_at: null,
        event_count: 0
      };
      state.timelines.set(event.response_id, timeline);
    }
    timeline.event_count++;
    timeline.last_activity_at = event.captured_at;
    if (event.event_kind === "observer_attached" || event.event_kind === "initial_snapshot") {
      if (!timeline.first_seen_at) timeline.first_seen_at = event.captured_at;
    }
    if (event.event_kind === "response_content_fingerprint_changed") {
      timeline.content_change_count++;
      if (!timeline.first_content_change_at) timeline.first_content_change_at = event.captured_at;
      timeline.last_content_change_at = event.captured_at;
      timeline.content_change_timestamps.push(event.captured_at);
      if (timeline.content_change_timestamps.length > MAX_CONTENT_CHANGES_PER_RESPONSE) {
        timeline.content_change_timestamps.shift();
      }
    }
    if (event.event_kind === "response_detached") timeline.detached_at = event.captured_at;
    if (event.event_kind === "response_reattached") timeline.reattached_at = event.captured_at;
    while (state.timelines.size > MAX_TIMELINE_RESPONSES) {
      const oldestKey = state.timelines.keys().next().value;
      state.timelines.delete(oldestKey);
    }
  }

  function record(input) {
    if (!input || !ALLOWED_EVENT_KINDS.has(input.event_kind) || !ALLOWED_SOURCES.has(input.source)) return null;
    const responseId = typeof input.response_id === "string" && input.response_id.trim()
      ? input.response_id.slice(0, 256) : null;
    const conversationId = typeof input.conversation_id === "string"
      ? input.conversation_id.slice(0, 256) : null;
    const contentHash = typeof input.content_hash === "string" && input.content_hash
      ? input.content_hash.slice(0, 128) : null;
    const scope = sanitizeScope(input.scope);
    if (!scope) return null;
    const change = sanitizeChange(input.change);

    if (input.event_kind === "dom_attribute_changed" &&
        change.attribute_name && change.old_value !== null && change.new_value !== null &&
        change.old_value === change.new_value) {
      state.noOpAttributesDropped++;
      return null;
    }

    const dedupeKey = input.event_kind === "initial_snapshot"
      ? [input.event_kind, responseId, contentHash, JSON.stringify(scope)].join("|") : null;
    if (dedupeKey && state.dedupe.has(dedupeKey)) return null;
    if (dedupeKey) state.dedupe.add(dedupeKey);

    const sequence = ++state.sequence;
    const event = {
      schema_version: 1,
      session_id: state.sessionId,
      event_id: state.sessionId + ":" + sequence,
      sequence,
      captured_at: new Date().toISOString(),
      response_id: responseId,
      conversation_id: conversationId,
      content_hash: contentHash,
      event_kind: input.event_kind,
      source: input.source,
      scope,
      change,
      signal_assessment: "observation"
    };
    updateTimeline(event);
    state.events.push(event);
    while (state.events.length > MAX_EVENTS) {
      const removed = state.events.shift();
      state.discarded++;
      if (removed?.event_kind === "initial_snapshot") {
        state.dedupe.delete([removed.event_kind, removed.response_id, removed.content_hash, JSON.stringify(removed.scope)].join("|"));
      }
    }
    if (responseId) {
      let count = state.events.filter(item => item.response_id === responseId).length;
      while (count > MAX_EVENTS_PER_RESPONSE) {
        const index = state.events.findIndex(item => item.response_id === responseId);
        if (index < 0) break;
        const [removed] = state.events.splice(index, 1);
        state.discarded++;
        count--;
        if (removed?.event_kind === "initial_snapshot") {
          state.dedupe.delete([removed.event_kind, removed.response_id, removed.content_hash, JSON.stringify(removed.scope)].join("|"));
        }
      }
    }
    return cloneEvent(event);
  }

  function buildCorrelations() {
    const responseTimelines = [...state.timelines.values()];
    const pageEvents = state.events.filter(event =>
      event.scope.relation === "page" &&
      event.event_kind === "chatgpt_generation_state_changed" &&
      event.change.current_state === "waiting_for_user"
    );
    return pageEvents.map(pageEvent => {
      const pageTime = Date.parse(pageEvent.captured_at);
      const candidates = responseTimelines
        .filter(item => {
          const activityTime = Date.parse(item.last_content_change_at);
          return Number.isFinite(pageTime) && Number.isFinite(activityTime) &&
            activityTime <= pageTime && pageTime - activityTime <= CORRELATION_WINDOW_MS;
        })
        .sort((a, b) =>
          Date.parse(b.last_content_change_at) - Date.parse(a.last_content_change_at)
        );
      const candidate = candidates[0] || null;
      return {
        page_event_id: pageEvent.event_id,
        page_state: pageEvent.change.current_state,
        page_state_at: pageEvent.captured_at,
        response_id: candidate?.response_id || null,
        response_last_content_change_at: candidate?.last_content_change_at || null,
        delta_ms: candidate
          ? Math.max(0, pageTime - Date.parse(candidate.last_content_change_at))
          : null,
        correlation_type: candidate ? "temporal_proximity_only" : "no_candidate_in_window",
        is_response_completion_evidence: false,
        note: "Page-level Composer state is not bound to a response; temporal proximity is diagnostic inference only."
      };
    });
  }

  function snapshot() {
    return {
      diagnostic_version: 2,
      session_id: state.sessionId,
      event_count: state.events.length,
      discarded_event_count: state.discarded,
      no_op_attribute_events_dropped: state.noOpAttributesDropped,
      overflow: state.discarded > 0 ? { event_kind: "diagnostic_overflow", discarded_event_count: state.discarded } : null,
      response_activity_timeline: [...state.timelines.values()].map(item => ({
        ...item,
        content_change_timestamps: [...item.content_change_timestamps]
      })),
      page_state_correlations: buildCorrelations(),
      events: state.events.map(cloneEvent)
    };
  }

  globalThis.CLEA_GENERATION_DIAGNOSTIC_EVENTS = Object.freeze({ record, snapshot });
})();