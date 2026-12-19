// 按内容格式分发到独立处理器；处理器只分析和生成预览元数据，不创建任务、不访问文件、不执行代码。
(() => {
  const MAX_ANALYZED_TEXT = 256 * 1024;

  function getSegmentText(segment) {
    return typeof segment?.text === "string" ? segment.text.slice(0, MAX_ANALYZED_TEXT) : "";
  }

  function countWords(value) {
    const matches = value.match(/[A-Za-z0-9_]+|[\u3400-\u9fff]/g);
    return matches ? matches.length : 0;
  }

  function analyzePlainText(segment) {
    const text = getSegmentText(segment);
    return { character_count: text.length, word_count: countWords(text), line_count: text ? text.split(/\r?\n/).length : 0 };
  }

  function analyzeMarkdown(segment) {
    const text = getSegmentText(segment);
    const headings = [...text.matchAll(/^\s{0,3}(#{1,6})\s+(.+)$/gm)];
    const list_items = [...text.matchAll(/^\s{0,3}(?:[-*+]\s+|\d+[.)]\s+)/gm)];
    const links = [...text.matchAll(/\[[^\]]+\]\(([^)]+)\)/g)];
    return {
      character_count: text.length,
      heading_count: headings.length,
      heading_levels: headings.map(match => match[1].length),
      list_item_count: list_items.length,
      link_count: links.length
    };
  }

  function analyzeJson(segment) {
    const text = getSegmentText(segment).trim();
    try {
      const value = JSON.parse(text);
      return {
        valid: true,
        root_type: Array.isArray(value) ? "array" : value === null ? "null" : typeof value,
        root_key_count: value && !Array.isArray(value) && typeof value === "object" ? Object.keys(value).length : null,
        array_length: Array.isArray(value) ? value.length : null
      };
    } catch (error) {
      return { valid: false, error_name: error?.name || "SyntaxError" };
    }
  }

  function analyzeMarkup(segment, format) {
    const text = getSegmentText(segment);
    const tag_count = (text.match(/<\/?[A-Za-z][^>]*>/g) || []).length;
    const has_doctype = /^\s*<!doctype\s+html\b/i.test(text);
    return { character_count: text.length, tag_count, has_doctype };
  }

  function analyzeCode(segment, descriptor) {
    const text = getSegmentText(segment);
    const languageAnalysis = globalThis.CLEA_ANALYZE_LANGUAGE_CODE?.(text, descriptor.language) || {
      language: descriptor.language || null,
      analyzer: "unavailable",
      character_count: text.length,
      line_count: text ? text.split(/\r?\n/).length : 0,
      structure: {},
      syntax_validation_performed: false,
      execution_performed: false
    };
    return { ...languageAnalysis, has_code: Boolean(text.trim()) };
  }

  function analyzeTable(segment) {
    const rows = Array.isArray(segment?.rows) ? segment.rows : [];
    const columns = rows.reduce((max, row) => Math.max(max, Array.isArray(row) ? row.length : 0), 0);
    return { row_count: rows.length, column_count: columns };
  }

  function analyzeImage(segment) {
    const image = segment?.image && typeof segment.image === "object" ? segment.image : segment;
    return {
      has_alt_text: typeof image?.alt === "string" && image.alt.length > 0,
      has_dimensions: Number.isFinite(image?.width) && Number.isFinite(image?.height),
      width: Number.isFinite(image?.width) ? image.width : null,
      height: Number.isFinite(image?.height) ? image.height : null
    };
  }

  function analyzeAudioVideo(segment, format) {
    const asset = segment?.[format] && typeof segment[format] === "object" ? segment[format] : segment;
    return {
      has_duration: Number.isFinite(asset?.duration),
      duration_seconds: Number.isFinite(asset?.duration) ? asset.duration : null,
      has_transcript: typeof asset?.transcript === "string" && asset.transcript.length > 0,
      payload_processed: false
    };
  }

  function analyzeFile(segment) {
    return {
      name: typeof segment?.name === "string" ? segment.name : null,
      mime_type: typeof segment?.mime_type === "string" ? segment.mime_type : null,
      size_bytes: Number.isFinite(segment?.size_bytes) ? segment.size_bytes : null,
      file_bytes_read: false
    };
  }

  function analyzeLink(segment) {
    const raw = typeof segment?.url === "string" ? segment.url : "";
    try {
      const url = new URL(raw);
      if (url.protocol !== "https:" && url.protocol !== "http:") throw new Error("unsupported scheme");
      return { valid_http_url: true, hostname: url.hostname, protocol: url.protocol.slice(0, -1) };
    } catch (_error) {
      return { valid_http_url: false, hostname: null, protocol: null };
    }
  }

  const handlers = Object.freeze({
    plain_text: (segment) => analyzePlainText(segment),
    markdown: (segment) => analyzeMarkdown(segment),
    json: (segment) => analyzeJson(segment),
    xml: (segment) => analyzeMarkup(segment, "xml"),
    html: (segment) => analyzeMarkup(segment, "html"),
    code: (segment, descriptor) => analyzeCode(segment, descriptor),
    table: (segment) => analyzeTable(segment),
    image: (segment) => analyzeImage(segment),
    audio: (segment) => analyzeAudioVideo(segment, "audio"),
    video: (segment) => analyzeAudioVideo(segment, "video"),
    file: (segment) => analyzeFile(segment),
    link: (segment) => analyzeLink(segment),
    other: () => ({ supported: false })
  });

  function processResponseContent(record, analysis) {
    const content = Array.isArray(record?.content) ? record.content : [];
    const descriptors = Array.isArray(analysis?.segments) ? analysis.segments : [];
    const results = descriptors.map(descriptor => {
      const handler = handlers[descriptor.format] || handlers.other;
      let result;
      try {
        result = handler(content[descriptor.index] || {}, descriptor);
      } catch (error) {
        result = { handler_error: error?.name || "Error" };
      }
      return {
        index: descriptor.index,
        format: descriptor.format,
        handler: handlers[descriptor.format] ? descriptor.format : "other",
        status: result?.handler_error ? "handler_error" : "analyzed",
        result
      };
    });
    return {
      schema_version: 1,
      response_id: typeof record?.response_id === "string" ? record.response_id : null,
      handler_count: results.length,
      results
    };
  }

  globalThis.CLEA_PROCESS_RESPONSE_CONTENT = processResponseContent;
})();
