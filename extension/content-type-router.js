// 按响应内容片段识别格式；只做分类，不推断用户意图，也不执行任何操作。
(() => {
  const MAX_SEGMENTS = 256;
  const MAX_TEXT_LENGTH = 256 * 1024;

  function normalizedLanguage(value) {
    if (typeof value !== "string") return null;
    const language = value.trim().toLowerCase();
    if (!language) return null;
    const aliases = {
      js: "javascript", jsx: "javascript", ts: "typescript", tsx: "typescript",
      ps: "powershell", sh: "bash", shell: "bash", py: "python",
      yml: "yaml", md: "markdown", htm: "html"
    };
    return aliases[language] || language;
  }

  function isMarkdown(text) {
    return /(^|\n)\s{0,3}(#{1,6}\s|>\s|[-*+]\s|\d+[.)]\s|\|.*\|\s*\n\|?[-:| ]+\|?)/.test(text) ||
      /(^|\n)\s*`{3,}|(^|\n)\s*~{3,}/.test(text) ||
      /\[[^\]]+\]\([^)]+\)/.test(text);
  }

  function classifyText(text) {
    const value = text.trim();
    if (!value) return { format: "plain_text", subtype: "empty" };
    if (value.length <= MAX_TEXT_LENGTH) {
      try {
        JSON.parse(value);
        return { format: "json", subtype: "valid_json_text" };
      } catch (_error) {}
    }
    if (/^<!doctype\s+html\b|^<html\b/i.test(value)) {
      return { format: "html", subtype: "html_document" };
    }
    if (/^<\?xml\b|^<[A-Za-z_][\w:.-]*(?:\s|>|\/)/.test(value)) {
      return { format: "xml", subtype: "xml_or_markup_text" };
    }
    if (isMarkdown(value)) return { format: "markdown", subtype: "markdown_text" };
    return { format: "plain_text", subtype: "prose" };
  }

  function classifySegment(segment) {
    const type = typeof segment?.type === "string" ? segment.type.toLowerCase() : "unknown";
    if (type === "text") {
      const text = typeof segment.text === "string" ? segment.text : "";
      return { source_type: type, ...classifyText(text), language: null, character_count: text.length };
    }
    if (type === "code") {
      const text = typeof segment.text === "string" ? segment.text : "";
      const language = normalizedLanguage(segment.language);
      const inferred = language === "json" ? { format: "json", subtype: "json_code" }
        : language === "markdown" ? { format: "markdown", subtype: "markdown_code" }
        : language === "html" ? { format: "html", subtype: "html_code" }
        : language === "xml" ? { format: "xml", subtype: "xml_code" }
        : { format: "code", subtype: language || "language_unspecified" };
      return { source_type: type, ...inferred, language, character_count: text.length };
    }
    const known = {
      json: ["json", "json_document"],
      markdown: ["markdown", "markdown_document"],
      html: ["html", "html_document"],
      xml: ["xml", "xml_document"],
      table: ["table", "tabular_data"],
      image: ["image", "image_reference"],
      audio: ["audio", "audio_reference"],
      video: ["video", "video_reference"],
      file: ["file", "file_attachment"],
      link: ["link", "hyperlink"]
    };
    const [format, subtype] = known[type] || ["other", "unclassified_segment"];
    return {
      source_type: type,
      format,
      subtype,
      language: null,
      character_count: 0
    };
  }

  function analyzeResponseContent(record) {
    const content = Array.isArray(record?.content) ? record.content : [];
    const limited = content.slice(0, MAX_SEGMENTS);
    const segments = limited.map((segment, index) => ({ index, ...classifySegment(segment) }));
    const formats = [...new Set(segments.map(segment => segment.format))];
    return {
      schema_version: 1,
      response_id: typeof record?.response_id === "string" ? record.response_id : null,
      segment_count: segments.length,
      truncated: content.length > MAX_SEGMENTS,
      formats,
      segments
    };
  }

  globalThis.CLEA_ANALYZE_RESPONSE_CONTENT = analyzeResponseContent;
})();
