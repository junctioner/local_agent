[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string]$Branch,

    [Parameter(Mandatory = $false)]
    [string[]]$Tests = @(),

    [Parameter(Mandatory = $false)]
    [switch]$SkipBuild,

    [Parameter(Mandatory = $false)]
    [string]$PythonPath = "D:\Develop\Python312\python.exe",

    [Parameter(Mandatory = $false)]
    [string]$FirefoxPath = "",

    [Parameter(Mandatory = $false)]
    [string]$FirefoxProfile = ""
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
        [Parameter(Mandatory = $true)]
        [string]$FilePath,

        [Parameter(Mandatory = $false)]
        [string[]]$Arguments = @()
    )

    Write-Host "> $FilePath $($Arguments -join ' ')"

    # Windows PowerShell 5.1 can convert native stderr output into NativeCommandError
    # records. Redirect both streams to files and use the process exit code as the
    # only success/failure signal.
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

    if (-not (Test-Path ".git")) {
        throw "Git repository not found: $RepoRoot"
    }

    $CurrentBranch = (& git branch --show-current).Trim()
    if ($LASTEXITCODE -ne 0) {
        throw "Unable to determine current Git branch."
    }

    $GitStatus = @(& git status --porcelain)
    if ($LASTEXITCODE -ne 0) {
        throw "Unable to check Git working tree."
    }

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

    if ($LASTEXITCODE -ne 0) {
        throw "Remote branch does not exist: origin/$Branch"
    }

    Invoke-Checked -FilePath "git" -Arguments @(
        "switch",
        "-C",
        $Branch,
        "--track",
        "origin/$Branch"
    )

    Invoke-Checked -FilePath "git" -Arguments @(
        "reset",
        "--hard",
        "origin/$Branch"
    )

    $ResolvedBranch = (& git branch --show-current).Trim()
    $Head = (& git rev-parse HEAD).Trim()

    if ($LASTEXITCODE -ne 0) {
        throw "Unable to read Git HEAD."
    }

    if ($ResolvedBranch -ne $Branch) {
        throw "Branch mismatch. Expected '$Branch', got '$ResolvedBranch'."
    }

    Write-Host "Branch: $ResolvedBranch"
    Write-Host "HEAD:   $Head"

    Write-Section "3. NODE.JS VALIDATION"

    $NodeVersionText = (& node --version).Trim()

    if ($LASTEXITCODE -ne 0) {
        throw "Node.js is unavailable."
    }

    if ($NodeVersionText -notmatch '^v(\d+)\.') {
        throw "Unable to parse Node.js version: $NodeVersionText"
    }

    $NodeMajor = [int]$Matches[1]

    if ($NodeMajor -lt 22) {
        throw "Node.js 22 or later is required. Current version: $NodeVersionText"
    }

    Write-Host "Node.js: $NodeVersionText"

    Write-Section "4. PYTHON / SQLITE VALIDATION"

    if (-not (Test-Path $PythonPath)) {
        throw "Python executable not found: $PythonPath"
    }

    $TempPythonFile = Join-Path `
        ([System.IO.Path]::GetTempPath()) `
        ("clea-python-check-" + [guid]::NewGuid().ToString("N") + ".py")

    @'
import sys
import sqlite3

print("Python:", sys.version.split()[0])
print("SQLite:", sqlite3.sqlite_version)

if sys.version_info < (3, 12):
    raise SystemExit("Python 3.12 or later is required.")

sqlite_version = tuple(
    int(part) for part in sqlite3.sqlite_version.split(".")[:3]
)

if sqlite_version < (3, 37, 0):
    raise SystemExit("SQLite 3.37.0 or later is required.")
'@ | Set-Content -Path $TempPythonFile -Encoding UTF8

    Invoke-Checked -FilePath $PythonPath -Arguments @($TempPythonFile)

    Write-Section "5. JAVASCRIPT SYNTAX VALIDATION"

    $SyntaxFiles = @()
    $SyntaxFiles += @(Get-ChildItem "extension" -Filter "*.js" -File | ForEach-Object { $_.FullName })
    $SyntaxFiles += @((Resolve-Path "content/content.js").Path)
    $SyntaxFiles += @(Get-ChildItem "sidebar" -Filter "*.js" -File | ForEach-Object { $_.FullName })
    $SyntaxFiles += @(Get-ChildItem "scripts" -Filter "*.mjs" -File | ForEach-Object { $_.FullName })

    foreach ($File in $SyntaxFiles) {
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

            if (-not $NormalizedTest.StartsWith("tests\")) {
                throw "Test path must be inside tests/: $TestFile"
            }

            if (-not (Test-Path $NormalizedTest -PathType Leaf)) {
                throw "Test file not found: $TestFile"
            }

            $ResolvedTests += $NormalizedTest
        }

        Write-Host "Selected test files:"
        $ResolvedTests | ForEach-Object {
            Write-Host "  $_"
        }

        #$NodeTestArguments = @("--test") + $ResolvedTests

        #Invoke-Checked -FilePath "node" -Arguments $NodeTestArguments
        $JavaScriptTests = @(
            $ResolvedTests | Where-Object {
                [System.IO.Path]::GetExtension($_) -eq ".js"
            }
        )

        $PythonTests = @(
            $ResolvedTests | Where-Object {
                [System.IO.Path]::GetExtension($_) -eq ".py"
            }
        )

        $UnsupportedTests = @(
            $ResolvedTests | Where-Object {
                #@(".js", ".py") -notcontains [System.IO.Path]::GetExtension($_)
                @(".js", ".py") -notcontains [System.IO.Path]::GetExtension($_)
            }
        )

        if ($UnsupportedTests.Count -gt 0) {
            throw "Unsupported test file extensions: $($UnsupportedTests -join ', ')"
        }

        if ($JavaScriptTests.Count -gt 0) {
            Write-Host "`nRunning JavaScript tests..." -ForegroundColor Cyan

            $NodeTestArguments = @("--test") + $JavaScriptTests

            Invoke-Checked -FilePath "node" -Arguments $NodeTestArguments
        }

        if ($PythonTests.Count -gt 0) {
            if (-not (Test-Path $PythonPath -PathType Leaf)) {
                throw "Python executable not found: $PythonPath"
            }

            foreach ($PythonTest in $PythonTests) {
                Write-Host "`nRunning Python test: $PythonTest" -ForegroundColor Cyan

                $PythonTestName = Split-Path $PythonTest -Leaf

                Invoke-Checked -FilePath $PythonPath -Arguments @(
                    "-m",
                    "unittest",
                    "discover",
                    "-s",
                    "tests",
                    "-p",
                    $PythonTestName,
                    "-v"
                )
            }
        }
    }

    if (-not $SkipBuild) {
        Write-Section "7. BUILD FIREFOX EXTENSION"

        Invoke-Checked -FilePath "node" -Arguments @(
            ".\scripts\build-extension.mjs"
        )

        Write-Section "8. BUILD OUTPUT VALIDATION"

        $DistRoot = Join-Path $RepoRoot "dist"
        $ManifestPath = Join-Path $DistRoot "manifest.json"

        if (-not (Test-Path $ManifestPath)) {
            throw "Build output missing: dist\manifest.json"
        }

        $BuildInfoPath = Join-Path $DistRoot "extension/build-info.js"
        if (-not (Test-Path $BuildInfoPath -PathType Leaf) -or (Get-Item $BuildInfoPath).Length -eq 0) {
            throw "Build output missing or empty: dist\extension\build-info.js"
        }

        foreach ($Directory in @("content", "sidebar")) {
            if (-not (Test-Path (Join-Path $DistRoot $Directory) -PathType Container)) {
                throw "Build output directory missing: dist\$Directory"
            }
        }

        $Manifest = Get-Content $ManifestPath -Raw | ConvertFrom-Json
        if ($Manifest.manifest_version -ne 3) {
            throw "Unexpected manifest_version."
        }

        Write-Host "Manifest validation passed."
        Write-Host "Build info found."
        Write-Host "Content and sidebar build directories found."

        Write-Host "Firefox reload is intentionally not started by this script."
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
    Write-Host "Firefox reload: intentionally disabled."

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