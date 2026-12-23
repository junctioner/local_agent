(() => {
  const LOG_FIELDS = [
    "outcome", "code", "role", "checked_at", "response_id",
    "completion_status", "task_id", "reason"
  ];

  function build(input = {}) {
    const pageState = input.pageState && typeof input.pageState === "object"
      ? input.pageState : null;
    const snapshot = input.eventSnapshot && typeof input.eventSnapshot === "object"
      ? input.eventSnapshot : null;
    const events = Array.isArray(snapshot?.events) ? snapshot.events : [];
    if (!pageState && events.length === 0) return null;

    const byResponse = new Map();
    const pageEvents = [];
    for (const event of events) {
      if (!event || typeof event !== "object") continue;
      const id = typeof event.response_id === "string" && event.response_id.trim()
        ? event.response_id : null;
      if (!id) {
        pageEvents.push(event);
        continue;
      }
      if (!byResponse.has(id)) {
        byResponse.set(id, {
          response_id: id,
          conversation_ids: [],
          content_hashes: [],
          events: []
        });
      }
      const group = byResponse.get(id);
      if (event.conversation_id && !group.conversation_ids.includes(event.conversation_id)) {
        group.conversation_ids.push(event.conversation_id);
      }
      if (event.content_hash && !group.content_hashes.includes(event.content_hash)) {
        group.content_hashes.push(event.content_hash);
      }
      group.events.push(event);
    }

    const responseIds = new Set(byResponse.keys());
    const protocolResults = (Array.isArray(input.protocolLogs) ? input.protocolLogs : [])
      .filter(item => item && typeof item.response_id === "string" && responseIds.has(item.response_id))
      .map(item => Object.fromEntries(LOG_FIELDS
        .filter(key => item[key] !== undefined)
        .map(key => [key, item[key]])));

    return {
      diagnostic_version: 2,
      captured_at: input.capturedAt || new Date().toISOString(),
      policy: {
        purpose: "diagnostic_only",
        completion_decisions_created: false,
        unconfirmed_must_not_be_promoted: true
      },
      page_state: pageState,
      composer_diagnostic: input.composerDiagnostic || null,
      event_history: {
        schema_version: snapshot?.diagnostic_version ?? null,
        session_id: snapshot?.session_id ?? null,
        event_count: events.length,
        discarded_event_count: Number.isInteger(snapshot?.discarded_event_count)
          ? snapshot.discarded_event_count : 0,
        overflow: snapshot?.overflow ?? null,
        page_events: pageEvents,
        responses: [...byResponse.values()]
      },
      protocol_results: protocolResults
    };
  }

  globalThis.CLEA_GENERATION_DIAGNOSTIC_EXPORT = Object.freeze({ build });
})();
