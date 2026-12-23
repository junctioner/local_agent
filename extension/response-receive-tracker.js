// 为每次后台响应接收生成可持久化的计数摘要；只诊断，不拦截重复消息。
(() => {
  function track(previous, responseId, receivedAt) {
    const sameResponse = previous?.response_id === responseId;
    const priorCount = sameResponse && Number.isInteger(previous.receive_count)
      ? previous.receive_count : 0;
    const receiveCount = priorCount + 1;
    return {
      response_id: responseId,
      receive_count: receiveCount,
      first_received_at: sameResponse && previous.first_received_at
        ? previous.first_received_at : receivedAt,
      last_received_at: receivedAt,
      duplicate_detected: receiveCount > 1,
      duplicate_reason: receiveCount > 1 ? "SAME_RESPONSE_ID_RECEIVED_AGAIN" : null
    };
  }

  globalThis.CLEA_TRACK_RESPONSE_RECEIVE = track;
})();
