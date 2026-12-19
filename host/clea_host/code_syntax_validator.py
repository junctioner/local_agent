"""受限的代码语法验证器。

只解析用户提供的源码，不导入、编译执行或运行源码。
PowerShell 验证通过固定的 Parser API 脚本完成；源码只通过标准输入传递。
"""
from __future__ import annotations

import ast
import base64
import json
import os
import shutil
import subprocess
from typing import Any

MAX_SOURCE_CHARS = 256 * 1024
MAX_ERRORS = 50
PARSER_TIMEOUT_SECONDS = 5
MAX_DIAGNOSTIC_CHARS = 4000

_POWERSHELL_PARSER_SCRIPT = r"""
[Console]::InputEncoding = New-Object System.Text.UTF8Encoding($false)
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
$ErrorActionPreference = 'Stop'
$source = [Console]::In.ReadToEnd()
$tokens = $null
$parseErrors = $null
[void][System.Management.Automation.Language.Parser]::ParseInput(
    $source, [ref]$tokens, [ref]$parseErrors
)
$result = [ordered]@{
    syntax_valid = ($parseErrors.Count -eq 0)
    error_count = $parseErrors.Count
    token_count = $tokens.Count
    errors = @(
        $parseErrors | Select-Object -First 50 | ForEach-Object {
            [ordered]@{
                message = $_.Message
                line = $_.Extent.StartLineNumber
                column = $_.Extent.StartColumnNumber
            }
        }
    )
}
[Console]::Out.Write(($result | ConvertTo-Json -Compress -Depth 4))
"""


def _validate_source(source: Any) -> tuple[str | None, dict[str, Any] | None]:
    if not isinstance(source, str):
        return None, {"available": True, "syntax_valid": False, "error": "SOURCE_MUST_BE_TEXT"}
    if len(source) > MAX_SOURCE_CHARS:
        return None, {"available": True, "syntax_valid": False, "error": "SOURCE_TOO_LARGE"}
    return source, None


def validate_python(source: str) -> dict[str, Any]:
    """使用 Python AST 解析语法；不导入模块或执行源码。"""
    text, failure = _validate_source(source)
    if failure:
        return failure
    try:
        tree = ast.parse(text, mode="exec")
    except (SyntaxError, RecursionError, MemoryError) as error:
        return {
            "available": True,
            "syntax_valid": False,
            "parser": "python_ast",
            "error_count": 1,
            "errors": [{
                "message": error.msg if isinstance(error, SyntaxError) else type(error).__name__,
                "line": error.lineno if isinstance(error, SyntaxError) else None,
                "column": error.offset if isinstance(error, SyntaxError) else None,
            }],
            "execution_performed": False,
        }

    nodes = list(ast.walk(tree))
    return {
        "available": True,
        "syntax_valid": True,
        "parser": "python_ast",
        "error_count": 0,
        "structure": {
            "imports": sum(isinstance(node, (ast.Import, ast.ImportFrom)) for node in nodes),
            "functions": sum(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) for node in nodes),
            "classes": sum(isinstance(node, ast.ClassDef) for node in nodes),
        },
        "execution_performed": False,
    }


def validate_powershell(source: str) -> dict[str, Any]:
    """通过 PowerShell Parser API 解析源码，不调用 Invoke-Expression。"""
    text, failure = _validate_source(source)
    if failure:
        return failure
    executable = shutil.which("pwsh") or shutil.which("powershell.exe") or shutil.which("powershell")
    if not executable:
        return {
            "available": False,
            "syntax_valid": None,
            "parser": "powershell_language_parser",
            "error": "POWERSHELL_PARSER_UNAVAILABLE",
            "execution_performed": False,
        }

    encoded_script = base64.b64encode(
        _POWERSHELL_PARSER_SCRIPT.encode("utf-16le")
    ).decode("ascii")
    try:
        completed = subprocess.run(
            [
                executable, "-NoLogo", "-NoProfile", "-NonInteractive",
                "-EncodedCommand", encoded_script,
            ],
            input=text.encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=PARSER_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {
            "available": True,
            "syntax_valid": None,
            "parser": "powershell_language_parser",
            "error": "PARSER_TIMEOUT",
            "execution_performed": False,
        }
    except OSError:
        return {
            "available": False,
            "syntax_valid": None,
            "parser": "powershell_language_parser",
            "error": "PARSER_START_FAILED",
            "execution_performed": False,
        }

    try:
        output = completed.stdout.decode("utf-8").strip()
        parsed = json.loads(output)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {
            "available": True,
            "syntax_valid": None,
            "parser": "powershell_language_parser",
            "error": "PARSER_OUTPUT_INVALID",
            "execution_performed": False,
        }

    if completed.returncode != 0 or not isinstance(parsed, dict):
        return {
            "available": True,
            "syntax_valid": None,
            "parser": "powershell_language_parser",
            "error": "PARSER_FAILED",
            "execution_performed": False,
        }

    errors = parsed.get("errors")
    if not isinstance(errors, list):
        errors = []
    return {
        "available": True,
        "syntax_valid": parsed.get("syntax_valid") is True,
        "parser": "powershell_language_parser",
        "error_count": min(len(errors), MAX_ERRORS),
        "token_count": parsed.get("token_count") if type(parsed.get("token_count")) is int else None,
        "errors": errors[:MAX_ERRORS],
        "execution_performed": False,
    }


def validate_javascript(source: str) -> dict[str, Any]:
    """使用 Node.js --check 解析 JavaScript；仅传入 stdin，不执行源码。"""
    text, failure = _validate_source(source)
    if failure:
        return failure
    executable = shutil.which("node.exe") or shutil.which("node")
    if not executable:
        return {
            "available": False,
            "syntax_valid": None,
            "parser": "node_check",
            "error": "NODE_PARSER_UNAVAILABLE",
            "execution_performed": False,
        }

    parser_environment = os.environ.copy()
    # 防止继承的 Node 启动注入参数在语法检查前加载外部代码。
    parser_environment.pop("NODE_OPTIONS", None)
    parser_environment.pop("NODE_PATH", None)
    try:
        completed = subprocess.run(
            [executable, "--check", "--input-type=module"],
            input=text.encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=PARSER_TIMEOUT_SECONDS,
            check=False,
            env=parser_environment,
        )
    except subprocess.TimeoutExpired:
        return {
            "available": True,
            "syntax_valid": None,
            "parser": "node_check",
            "error": "PARSER_TIMEOUT",
            "execution_performed": False,
        }
    except OSError:
        return {
            "available": False,
            "syntax_valid": None,
            "parser": "node_check",
            "error": "PARSER_START_FAILED",
            "execution_performed": False,
        }

    diagnostic = (completed.stderr or completed.stdout).decode(
        "utf-8", errors="replace"
    ).strip()[:MAX_DIAGNOSTIC_CHARS]
    if completed.returncode == 0:
        return {
            "available": True,
            "syntax_valid": True,
            "parser": "node_check",
            "error_count": 0,
            "diagnostic": None,
            "execution_performed": False,
        }
    return {
        "available": True,
        "syntax_valid": False,
        "parser": "node_check",
        "error_count": 1,
        "diagnostic": diagnostic or "JAVASCRIPT_SYNTAX_ERROR",
        "execution_performed": False,
    }


def validate_code_syntax(language: str, source: str) -> dict[str, Any]:
    """按语言分派语法验证；不支持的语言返回明确的不可用状态。"""
    normalized = language.strip().lower() if isinstance(language, str) else ""
    if normalized == "python":
        return validate_python(source)
    if normalized in {"powershell", "pwsh", "ps1"}:
        return validate_powershell(source)
    if normalized in {"javascript", "js", "mjs", "cjs", "jsx"}:
        return validate_javascript(source)
    return {
        "available": False,
        "syntax_valid": None,
        "parser": None,
        "error": "LANGUAGE_NOT_SUPPORTED",
        "execution_performed": False,
    }
