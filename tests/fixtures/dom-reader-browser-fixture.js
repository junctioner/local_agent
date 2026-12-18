(() => {
  const output = document.getElementById("result");
  const assertions = [];
  function check(name, condition, detail) {
    assertions.push({ name, passed: Boolean(condition), detail: detail || null });
  }
  try {
    const root = document.getElementById("assistant-message");
    const result = globalThis.CLEA_EXTRACT_TARGET_BLOCKS(root);
    const blocks = result.blocks;
    check("schema version", result.schema_version === 1, result.schema_version);
    check("block order", blocks.map(block => block.type).join(",") === "text,code,text,writing_block,text,code",
      blocks.map(block => block.type));
    const codeBlocks = blocks.filter(block => block.type === "code");
    check("JavaScript language", codeBlocks[0]?.language === "javascript", codeBlocks[0]?.language);
    check("code indentation preserved", codeBlocks[0]?.text.includes("\n    return"), codeBlocks[0]?.text);
    check("PowerShell language", codeBlocks[1]?.language === "powershell", codeBlocks[1]?.language);
    const writing = blocks.find(block => block.type === "writing_block");
    check("Writing Block body captured", writing?.text.includes("First paragraph of the draft.") &&
      writing?.text.includes("First item") && writing?.text.includes("Second item"), writing?.text);
    check("toolbar excluded", !writing?.text.includes("Copy writing block") &&
      !writing?.text.includes("Toolbar-only content"), writing?.text);
    check("hidden content excluded", !writing?.text.includes("Hidden duplicate content"), writing?.text);
    const passed = assertions.every(item => item.passed);
    output.className = passed ? "pass" : "fail";
    output.textContent = JSON.stringify({ status: passed ? "passed" : "failed", assertions }, null, 2);
  } catch (error) {
    output.className = "fail";
    output.textContent = JSON.stringify({ status: "error", message: String(error?.stack || error) }, null, 2);
  }
})();
