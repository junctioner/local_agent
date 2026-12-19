[CmdletBinding()]
param(
    [string]$RepoPath = "D:\workspace.git\local_agent",
    [string]$Branch = "refactor/content-type-driven-response-processing",
    [string]$FocusedTest = "",
    [string[]]$NodeFocusedTests = @("tests/content-type-router.test.js", "tests/content-handler-registry.test.js"),
    [switch]$SkipFullPython,
    [switch]$SkipBuild,
    [string]$LogName = "clea-validation"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $RepoPath -PathType Container)) {
    throw "Repository directory not found: $RepoPath"
}
Set-Location -LiteralPath $RepoPath

$LogDir = Join-Path $RepoPath "artifacts"
if (-not (Test-Path -LiteralPath $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}
$Timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$UpdateLog = Join-Path $LogDir "$LogName-update-$Timestamp.log"
$FocusedLog = Join-Path $LogDir "$LogName-focused-$Timestamp.log"
$NodeLog = Join-Path $LogDir "$LogName-node-$Timestamp.log"
$FullLog = Join-Path $LogDir "$LogName-full-$Timestamp.log"

function Invoke-NativeLogged {
    param(
        [Parameter(Mandatory = $true)][string]$Title,
        [Parameter(Mandatory = $true)][string]$Executable,
        [Parameter(Mandatory = $true)][string[]]$Arguments,
        [Parameter(Mandatory = $true)][string]$LogPath
    )

    Write-Host ""
    Write-Host "========== $Title ==========" -ForegroundColor Cyan
    $previousPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $Executable @Arguments 2>&1 |
            ForEach-Object { "$_" } |
            Out-File -LiteralPath $LogPath -Encoding utf8
        $exitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $previousPreference
    }

    if ($exitCode -ne 0) {
        Write-Host "FAILED: $Title (exit code: $exitCode)" -ForegroundColor Red
        if (Test-Path -LiteralPath $LogPath) {
            Get-Content -LiteralPath $LogPath -Tail 50
        }
        throw "$Title failed with exit code $exitCode"
    }

    Write-Host "PASSED: $Title" -ForegroundColor Green
    if (Test-Path -LiteralPath $LogPath) {
        Get-Content -LiteralPath $LogPath -Tail 30
    }
}

Invoke-NativeLogged -Title "Git fetch" -Executable "git" -Arguments @("fetch", "origin", $Branch) -LogPath $UpdateLog
Invoke-NativeLogged -Title "Switch to target branch" -Executable "git" -Arguments @("switch", $Branch) -LogPath $UpdateLog
Invoke-NativeLogged -Title "Git fast-forward update" -Executable "git" -Arguments @("pull", "--ff-only", "origin", $Branch) -LogPath $UpdateLog

if (-not [string]::IsNullOrWhiteSpace($FocusedTest)) {
    Invoke-NativeLogged -Title "Focused Python unittest" -Executable "py" -Arguments @("-3.12", "-m", "unittest", $FocusedTest, "-v") -LogPath $FocusedLog
}

if ($NodeFocusedTests.Count -gt 0) {
    foreach ($testPath in $NodeFocusedTests) {
        if ($testPath -notmatch '^tests/[A-Za-z0-9._-]+\.test\.js$') {
            throw "Node test path must be a tests/*.test.js relative path: $testPath"
        }
        if (-not (Test-Path -LiteralPath (Join-Path $RepoPath $testPath.Replace('/', '\')) -PathType Leaf)) {
            throw "Node test file not found: $testPath"
        }
    }
    $nodeArguments = @("--test") + $NodeFocusedTests
    Invoke-NativeLogged -Title "Focused Node.js tests" -Executable "node" -Arguments $nodeArguments -LogPath $NodeLog
}

if (-not $SkipFullPython) {
    Invoke-NativeLogged -Title "Full Windows unittest suite" -Executable "py" -Arguments @("-3.12", "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v") -LogPath $FullLog
}

if (-not $SkipBuild) {
    Invoke-NativeLogged -Title "Build Firefox extension" -Executable "node" -Arguments @("scripts/build-extension.mjs") -LogPath (Join-Path $LogDir "$LogName-build-$Timestamp.log")
}

Write-Host ""
Write-Host "========== VALIDATION COMPLETE ==========" -ForegroundColor Green
Write-Host "Branch:       $Branch"
Write-Host "Python focus: $FocusedTest"
Write-Host "Node focus:   $($NodeFocusedTests -join ', ')"
Write-Host "Build:        $(-not $SkipBuild)"
Write-Host "Update log:   $UpdateLog"
if (-not [string]::IsNullOrWhiteSpace($FocusedTest)) {
    Write-Host "Focused log:  $FocusedLog"
}
if ($NodeFocusedTests.Count -gt 0) {
    Write-Host "Node log:     $NodeLog"
}
if (-not $SkipFullPython) {
    Write-Host "Full log:     $FullLog"
}
Write-Host "HEAD:         $(git rev-parse HEAD)"
