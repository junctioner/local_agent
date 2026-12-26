[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][ValidateNotNullOrEmpty()][string]$Branch,
    [Parameter(Mandatory = $false)][string[]]$Tests = @(),
    [Parameter(Mandatory = $false)][switch]$SkipBuild,
    [Parameter(Mandatory = $false)][string]$PythonPath = "D:\Develop\Python312\python.exe",
    [Parameter(Mandatory = $false)][string]$FirefoxPath = "",
    [Parameter(Mandatory = $false)][string]$FirefoxProfile = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$OriginalLocation = Get-Location
$TempPythonFile = $null

. (Join-Path $PSScriptRoot "command-line-quoting.ps1")

function Write-Section {
    param([string]$Message)
    Write-Host ""
    Write-Host "========== $Message ==========" -ForegroundColor Cyan
}

function Invoke-Checked {
    param(
        [Parameter(Mandatory = $true)][string]$FilePath,
        [Parameter(Mandatory = $false)][string[]]$Arguments = @()
    )

    Write-Host "> $FilePath $($Arguments -join ' ')"

    # Windows PowerShell 5.1 can turn native stderr lines into NativeCommandError
    # records even when streams are merged with 2>&1. Launch the process with
    # redirected files instead, so stdout/stderr remain plain text and the process
    # exit code is the only success/failure signal.
    $Command = Get-Command $FilePath -CommandType Application -ErrorAction Stop | Select-Object -First 1
    $ResolvedFilePath = $Command.Source
    if ([string]::IsNullOrWhiteSpace($ResolvedFilePath)) {
        $ResolvedFilePath = $Command.Definition
    }

    $StdoutFile = [System.IO.Path]::GetTempFileName()
    $StderrFile = [System.IO.Path]::GetTempFileName()
    try {
        $QuotedArguments = @($Arguments | ForEach-Object {
            ConvertTo-WindowsCommandLineArgument -Argument $_
        })
        $ArgumentLine = $QuotedArguments -join ' '
        $Process = Start-Process -FilePath $ResolvedFilePath -ArgumentList $ArgumentLine -WorkingDirectory (Get-Location).Path -RedirectStandardOutput $StdoutFile -RedirectStandardError $StderrFile -Wait -PassThru -NoNewWindow

        if (Test-Path $StdoutFile) {
            Get-Content -Path $StdoutFile | ForEach-Object { Write-Host $_ }
        }
        if (Test-Path $StderrFile) {
            Get-Content -Path $StderrFile | ForEach-Object { Write-Host $_ }
        }

        $CommandExitCode = $Process.ExitCode
    }
    finally {
        Remove-Item -Path $StdoutFile, $StderrFile -Force -ErrorAction SilentlyContinue
    }

    if ($CommandExitCode -ne 0) {
        throw "Command failed with exit code $CommandExitCode : $FilePath"
    }
}

try {
    Set-Location $RepoRoot
    Write-Section "1. REPOSITORY VALIDATION"
    if (-not (Test-Path ".git")) { throw "Git repository not found: $RepoRoot" }

    $CurrentBranch = (& git branch --show-current).Trim()
    if ($LASTEXITCODE -ne 0) { throw "Unable to determine current Git branch." }

    $GitStatus = @(& git status --porcelain)
    if ($LASTEXITCODE -ne 0) { throw "Unable to check Git working tree." }
    if ($GitStatus.Count -gt 0) {
        Write-Host ($GitStatus -join "`n") -ForegroundColor Yellow
        throw "Working tree is not clean. Commit or stash changes before rebuilding."
    }

    Write-Host "Repository: $RepoRoot"
    Write-Host "Current branch: $CurrentBranch"
    Write-Host "Target branch: $Branch"

    Write-Section "2. UPDATE REMOTE BRANCH"
    Invoke-Checked -FilePath "git" -Arguments @("fetch", "origin")
    $RemoteBranch = "refs/remotes/origin/$Branch"
    & git show-ref --verify --quiet $RemoteBranch
    if ($LASTEXITCODE -ne 0) { throw "Remote branch does not exist: origin/$Branch" }

    Invoke-Checked -FilePath "git" -Arguments @("switch", "-C", $Branch, "--track", "origin/$Branch")
    Invoke-Checked -FilePath "git" -Arguments @("reset", "--hard", "origin/$Branch")

    $ResolvedBranch = (& git branch --show-current).Trim()
    $Head = (& git rev-parse HEAD).Trim()
    if ($LASTEXITCODE -ne 0) { throw "Unable to read Git HEAD." }
    if ($ResolvedBranch -ne $Branch) { throw "Branch mismatch. Expected '$Branch', got '$ResolvedBranch'." }
    Write-Host "Branch: $ResolvedBranch"
    Write-Host "HEAD:   $Head"

    Write-Section "3. NODE.JS VALIDATION"
    $NodeVersionText = (& node --version).Trim()
    if ($LASTEXITCODE -ne 0) { throw "Node.js is unavailable." }
    if ($NodeVersionText -notmatch '^v(\d+)\.') { throw "Unable to parse Node.js version: $NodeVersionText" }
    $NodeMajor = [int]$Matches[1]
    if ($NodeMajor -lt 22) { throw "Node.js 22 or later is required. Current version: $NodeVersionText" }
    Write-Host "Node.js: $NodeVersionText"

    Write-Section "4. PYTHON / SQLITE VALIDATION"
    if (-not (Test-Path $PythonPath)) { throw "Python executable not found: $PythonPath" }
    $TempPythonFile = Join-Path ([System.IO.Path]::GetTempPath()) ("clea-python-check-" + [guid]::NewGuid().ToString("N") + ".py")
@'
import sys
import sqlite3

print("Python:", sys.version.split()[0])
print("SQLite:", sqlite3.sqlite_version)
if sys.version_info < (3, 12):
    raise SystemExit("Python 3.12 or later is required.")
sqlite_version = tuple(int(part) for part in sqlite3.sqlite_version.split(".")[:3])
if sqlite_version < (3, 37, 0):
    raise SystemExit("SQLite 3.37.0 or later is required.")
'@ | Set-Content -Path $TempPythonFile -Encoding UTF8
    Invoke-Checked -FilePath $PythonPath -Arguments @($TempPythonFile)

    Write-Section "5. JAVASCRIPT SYNTAX VALIDATION"
    $SyntaxFiles = @(
        "extension/background.js",
        "extension/response-receive-tracker.js",
        "extension/response-task-recognizer.js",
        "extension/ps1-attachment-acquirer.js",
        "extension/task-manager.js",
        "sidebar/sidebar.js"
    )
    foreach ($File in $SyntaxFiles) {
        if (-not (Test-Path $File)) { throw "Required source file not found: $File" }
        Invoke-Checked -FilePath "node" -Arguments @("--check", $File)
    }

    Write-Section "6. SELECTED TESTS"
    if ($Tests.Count -eq 0) {
        Write-Host "No tests specified. Test execution skipped." -ForegroundColor Yellow
    }
    else {
        $ResolvedTests = @()
        foreach ($TestFile in $Tests) {
            $NormalizedTest = $TestFile.Replace("/", "\")
            if (-not $NormalizedTest.StartsWith("tests\")) { throw "Test path must be inside tests/: $TestFile" }
            if (-not (Test-Path $NormalizedTest -PathType Leaf)) { throw "Test file not found: $TestFile" }
            $ResolvedTests += $NormalizedTest
        }
        Write-Host "Selected test files:"
        $ResolvedTests | ForEach-Object { Write-Host "  $_" }

        $JavaScriptTests = @($ResolvedTests | Where-Object { [System.IO.Path]::GetExtension($_) -eq ".js" })
        $PythonTests = @($ResolvedTests | Where-Object { [System.IO.Path]::GetExtension($_) -eq ".py" })
        $UnsupportedTests = @($ResolvedTests | Where-Object { @(".js", ".py") -notcontains [System.IO.Path]::GetExtension($_) })
        if ($UnsupportedTests.Count -gt 0) { throw "Unsupported test file extensions: $($UnsupportedTests -join ', ')" }

        if ($JavaScriptTests.Count -gt 0) {
            Write-Host "`nRunning JavaScript tests..." -ForegroundColor Cyan
            Invoke-Checked -FilePath "node" -Arguments (@("--test") + $JavaScriptTests)
        }
        if ($PythonTests.Count -gt 0) {
            if (-not (Test-Path $PythonPath -PathType Leaf)) { throw "Python executable not found: $PythonPath" }
            foreach ($PythonTest in $PythonTests) {
                Write-Host "`nRunning Python test: $PythonTest" -ForegroundColor Cyan
                $PythonTestName = Split-Path $PythonTest -Leaf
                Invoke-Checked -FilePath $PythonPath -Arguments @("-m", "unittest", "discover", "-s", "tests", "-p", $PythonTestName, "-v")
            }
        }
    }

    if (-not $SkipBuild) {
        Write-Section "7. BUILD FIREFOX EXTENSION"
        Invoke-Checked -FilePath "node" -Arguments @(".\scripts\build-extension.mjs")

        Write-Section "8. BUILD OUTPUT VALIDATION"
        $DistRoot = Join-Path $RepoRoot "dist"
        $ManifestPath = Join-Path $DistRoot "manifest.json"
        if (-not (Test-Path $ManifestPath)) { throw "Build output missing: dist\manifest.json" }
        $Manifest = Get-Content $ManifestPath -Raw | ConvertFrom-Json
        if ($Manifest.manifest_version -ne 3) { throw "Unexpected manifest_version." }
        if ($Manifest.permissions -notcontains "downloads") { throw "Manifest is missing downloads permission." }
        $ManifestScripts = @($Manifest.background.scripts)
        if ($ManifestScripts -notcontains "extension/ps1-attachment-acquirer.js") { throw "Manifest does not load ps1-attachment-acquirer.js." }

        $RequiredBuildFiles = @(
            "extension/background.js",
            "extension/response-receive-tracker.js",
            "extension/response-task-recognizer.js",
            "extension/ps1-attachment-acquirer.js",
            "extension/task-manager.js",
            "sidebar/sidebar.js",
            "sidebar/sidebar.html",
            "extension/build-info.js"
        )
        foreach ($RelativeFile in $RequiredBuildFiles) {
            $FullPath = Join-Path $DistRoot $RelativeFile
            if (-not (Test-Path $FullPath -PathType Leaf)) { throw "Build output missing: dist\$RelativeFile" }
        }

        $BuiltFiles = Get-ChildItem -Path $DistRoot -Recurse -File
        $RequiredMarkers = @(
            "N08_POWERSHELL_COMMAND_EXTRACTION",
            "N06A_PS1_ATTACHMENT_ACQUISITION",
            "powershell_file_attachment",
            "renderResponseFlowDiagnostics"
        )
        foreach ($Marker in $RequiredMarkers) {
            $MarkerFound = $false
            foreach ($BuiltFile in $BuiltFiles) {
                $Match = Select-String -Path $BuiltFile.FullName -SimpleMatch $Marker -Quiet -ErrorAction SilentlyContinue
                if ($Match) { $MarkerFound = $true; break }
            }
            if (-not $MarkerFound) { throw "Build output marker not found: $Marker" }
        }
        Write-Host "Manifest validation passed."
        Write-Host "Required build files found."
        Write-Host "Required build markers found."

        # Extension reload is intentionally disabled; retain this block for later re-enabling.
        <#
        Write-Section "9. RELOAD FIREFOX EXTENSION WITH WEB-EXT"
        $WebExtCommand = Get-Command "web-ext" -ErrorAction SilentlyContinue
        if (-not $WebExtCommand) {
            $LocalWebExt = Join-Path $RepoRoot "node_modules\.bin\web-ext.cmd"
            if (Test-Path $LocalWebExt -PathType Leaf) { $WebExtExecutable = $LocalWebExt }
            else { throw "web-ext was not found. Install it with: npm install --global web-ext" }
        }
        else {
            $WebExtExecutable = $WebExtCommand.Source
            if ([string]::IsNullOrWhiteSpace($WebExtExecutable)) { $WebExtExecutable = $WebExtCommand.Name }
        }

        $WebExtArguments = @("run", "--source-dir", $DistRoot)
        if (-not [string]::IsNullOrWhiteSpace($FirefoxPath)) {
            if (-not (Test-Path $FirefoxPath -PathType Leaf)) { throw "Firefox executable not found: $FirefoxPath" }
            $WebExtArguments += @("--firefox", $FirefoxPath)
        }
        if (-not [string]::IsNullOrWhiteSpace($FirefoxProfile)) { $WebExtArguments += @("--firefox-profile", $FirefoxProfile) }

        Write-Host "Starting web-ext in the background with the validated dist directory."
        $WebExtStdout = Join-Path ([System.IO.Path]::GetTempPath()) ("clea-web-ext-" + [guid]::NewGuid().ToString("N") + ".out.log")
        $WebExtStderr = Join-Path ([System.IO.Path]::GetTempPath()) ("clea-web-ext-" + [guid]::NewGuid().ToString("N") + ".err.log")
        # On Windows, web-ext is commonly exposed as a .cmd shim. Start-Process
        # cannot execute .cmd files directly (Win32 error 193); launch it through
        # cmd.exe while keeping the validated arguments quoted.
        $QuotedWebExtArguments = @($WebExtArguments | ForEach-Object { '"' + ([string]$_).Replace('"', '\\"') + '"' })
        $WebExtCommandLine = '"' + $WebExtExecutable + '" ' + ($QuotedWebExtArguments -join ' ')
        $CommandProcessor = if ($env:ComSpec) { $env:ComSpec } else { Join-Path $env:SystemRoot 'System32\cmd.exe' }
        if (-not (Test-Path $CommandProcessor -PathType Leaf)) { throw "Windows command processor not found: $CommandProcessor" }
        $WebExtProcess = Start-Process -FilePath $CommandProcessor -ArgumentList @('/d', '/s', '/c', "`"$WebExtCommandLine`"") -WorkingDirectory $RepoRoot -RedirectStandardOutput $WebExtStdout -RedirectStandardError $WebExtStderr -PassThru
        Start-Sleep -Milliseconds 750
        $WebExtProcess.Refresh()
        if ($WebExtProcess.HasExited) {
            $WebExtExitCode = $WebExtProcess.ExitCode
            $WebExtError = if (Test-Path $WebExtStderr) { Get-Content $WebExtStderr -Raw } else { "" }
            throw "web-ext exited during startup with code $WebExtExitCode. $WebExtError"
        }
        Write-Host "web-ext started in background. PID: $($WebExtProcess.Id)"
        Write-Host "web-ext stdout: $WebExtStdout"
        Write-Host "web-ext stderr: $WebExtStderr"
        #>
    }
    else {
        Write-Section "7. BUILD SKIPPED"
        Write-Host "SkipBuild was specified; web-ext reload was also skipped."
    }

    Write-Section "COMPLETED"
    Write-Host "Branch: $ResolvedBranch"
    Write-Host "HEAD:   $Head"
    Write-Host "Tests:  $($Tests.Count)"
    Write-Host "Build:  $(if ($SkipBuild) { 'Skipped' } else { 'Completed' })"
    Write-Host "Web-ext: $(if ($SkipBuild) { 'Skipped' } else { 'Disabled by configuration' })"
    exit 0
}
catch {
    Write-Host ""
    Write-Host "FAILED: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
finally {
    if ($TempPythonFile -and (Test-Path $TempPythonFile)) {
        Remove-Item $TempPythonFile -Force -ErrorAction SilentlyContinue
    }
    Set-Location $OriginalLocation
}
