// 按语言提取代码结构特征；仅做静态文本分析，不等同于编译、Lint 或安全审计。
(() => {
  const MAX_CODE_LENGTH = 256 * 1024;

  function count(pattern, text) {
    return [...text.matchAll(pattern)].length;
  }

  function inspectJava(text) {
    return {
      imports: count(/^\s*import\s+(?:static\s+)?[\w.*]+\s*;/gm, text),
      type_declarations: count(/^\s*(?:(?:public|protected|private|abstract|final|static)\s+)*(?:class|interface|enum|record)\s+\w+/gm, text),
      method_like_declarations: count(/^\s*(?:(?:public|protected|private|static|final|abstract|synchronized)\s+)+[\w<>?,.\[\]]+\s+\w+\s*\([^;]*\)\s*(?:throws\s+[\w, ]+)?\s*\{/gm, text),
      package_declaration: /^\s*package\s+[\w.]+\s*;/m.test(text)
    };
  }

  function inspectPython(text) {
    return {
      imports: count(/^\s*(?:from\s+[\w.]+\s+import\s+|import\s+[\w.]+)/gm, text),
      functions: count(/^\s*(?:async\s+)?def\s+\w+\s*\(/gm, text),
      classes: count(/^\s*class\s+\w+/gm, text),
      decorators: count(/^\s*@\w+/gm, text),
      async_functions: count(/^\s*async\s+def\s+\w+/gm, text)
    };
  }

  function inspectPowerShell(text) {
    return {
      functions: count(/^\s*function\s+[\w-]+/gim, text),
      param_blocks: count(/^\s*param\s*\(/gim, text),
      pipeline_operators: count(/\|\s*(?=[\w$])/g, text),
      variable_references: count(/\$[\w:?]+/g, text),
      hashtable_literals: count(/@\{/g, text),
      advanced_function_markers: count(/^\s*\[(?:CmdletBinding|Parameter)\b/gim, text)
    };
  }

  function inspectJavaScript(text, isTypeScript) {
    return {
      imports: count(/^\s*import\s+(?:.+?\s+from\s+)?["'][^"']+["'];?/gm, text) +
        count(/^\s*const\s+\w+\s*=\s*require\(/gm, text),
      exports: count(/^\s*export\b/gm, text) + count(/module\.exports\s*=/g, text),
      functions: count(/^\s*(?:export\s+)?(?:async\s+)?function\s+\w+/gm, text) +
        count(/^\s*(?:export\s+)?(?:const|let)\s+\w+\s*=\s*(?:async\s*)?\([^)]*\)\s*=>/gm, text),
      classes: count(/^\s*(?:export\s+)?class\s+\w+/gm, text),
      async_markers: count(/\basync\b/g, text),
      await_markers: count(/\bawait\b/g, text),
      type_annotations_detected: isTypeScript && /:\s*(?:string|number|boolean|unknown|any|[A-Z]\w*(?:<[^>]+>)?)(?:\s*[=;,){])/m.test(text)
    };
  }

  const analyzers = Object.freeze({
    java: inspectJava,
    python: inspectPython,
    powershell: inspectPowerShell,
    javascript: text => inspectJavaScript(text, false),
    typescript: text => inspectJavaScript(text, true),
    jsx: text => inspectJavaScript(text, false),
    tsx: text => inspectJavaScript(text, true)
  });

  function analyzeLanguageCode(source, language) {
    const text = typeof source === "string" ? source.slice(0, MAX_CODE_LENGTH) : "";
    const normalized = typeof language === "string" ? language.toLowerCase() : "";
    const analyzer = analyzers[normalized];
    return {
      language: normalized || null,
      analyzer: analyzer ? normalized : "generic",
      analysis_scope: "static_text_patterns",
      truncated: typeof source === "string" && source.length > MAX_CODE_LENGTH,
      character_count: text.length,
      line_count: text ? text.split(/\r?\n/).length : 0,
      structure: analyzer ? analyzer(text) : {},
      syntax_validation_performed: false,
      execution_performed: false
    };
  }

  globalThis.CLEA_ANALYZE_LANGUAGE_CODE = analyzeLanguageCode;
})();
