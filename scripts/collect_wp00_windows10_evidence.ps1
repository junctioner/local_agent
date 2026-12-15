# WP00 E1 read-only Windows 10 environment evidence collector.
# This script does not install software, modify system settings, install Native Host,
# access CLEA databases, change Registry/ACL/DPAPI, or start any task/executor.
$ErrorActionPreference = "Continue"

function Section([string]$Name) {
    Write-Output ""
    Write-Output ("=" * 18 + " " + $Name + " " + "=" * 18)
}
function Run-Version([string]$Name, [string]$Command, [string[]]$Arguments = @("--version")) {
    $cmd = Get-Command $Command -ErrorAction SilentlyContinue
    if (-not $cmd) {
        Write-Output "$Name : NOT FOUND ($Command)"
        return
    }
    Write-Output "$Name path: $($cmd.Source)"
    try {
        $out = & $cmd.Source @Arguments 2>&1
        Write-Output ($out | Out-String).TrimEnd()
        Write-Output "exit_code: $LASTEXITCODE"
    } catch {
        Write-Output "ERROR: $($_.Exception.Message)"
    }
}

Section "COLLECTION TIME"
Write-Output (Get-Date -Format "yyyy-MM-ddTHH:mm:ssK")

Section "WINDOWS OS"
try {
    $cv = Get-ItemProperty "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion"
    [pscustomobject]@{
        ProductName      = $cv.ProductName
        EditionID        = $cv.EditionID
        DisplayVersion   = $cv.DisplayVersion
        ReleaseId        = $cv.ReleaseId
        CurrentBuild     = $cv.CurrentBuild
        UBR              = $cv.UBR
        FullBuild        = "$($cv.CurrentBuild).$($cv.UBR)"
        InstallationType = $cv.InstallationType
        BuildLabEx       = $cv.BuildLabEx
    } | Format-List | Out-String | Write-Output
    Get-CimInstance Win32_OperatingSystem |
        Select-Object Caption, Version, BuildNumber, OSArchitecture, LastBootUpTime |
        Format-List | Out-String | Write-Output
} catch { Write-Output "OS query ERROR: $($_.Exception.Message)" }

Section "WINDOWS SERVICING / UPDATE EVIDENCE"
try {
    Write-Output "Recent installed hotfixes (latest 15; this list alone does not prove ESU enrollment):"
    Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 15 HotFixID, Description, InstalledOn |
        Format-Table -AutoSize | Out-String | Write-Output
} catch { Write-Output "Get-HotFix ERROR: $($_.Exception.Message)" }
try {
    $esu = Get-CimInstance SoftwareLicensingProduct -ErrorAction Stop |
        Where-Object { $_.Name -match "ESU|Extended Security" -or $_.Description -match "ESU|Extended Security" } |
        Select-Object Name, Description, LicenseStatus, GracePeriodRemaining
    if ($esu) {
        Write-Output "ESU-related licensing products (LicenseStatus: 0=Unlicensed, 1=Licensed, 2=OOBGrace, 3=OOTGrace, 4=NonGenuineGrace, 5=Notification, 6=ExtendedGrace):"
        $esu | Format-List | Out-String | Write-Output
    } else {
        Write-Output "No ESU-related licensing product was returned by this query. This is NOT by itself proof of non-enrollment."
    }
} catch { Write-Output "ESU licensing query unavailable: $($_.Exception.Message)" }
Write-Output "Servicing channel (LTSC/General Availability) must be confirmed from the licensed Windows edition/channel documentation or organizational records; do not infer it from Build 19045 alone."

Section "TOOL VERSIONS"
Run-Version "Git" "git"
Run-Version "Node.js" "node"
Run-Version "Python default" "python"
Run-Version "Python 3.12 via launcher" "py" @("-3.12", "--version")
Run-Version "Python 3.10 via launcher" "py" @("-3.10", "--version")
$py = Get-Command py -ErrorAction SilentlyContinue
if ($py) {
    Write-Output "Python Launcher installations (py -0p):"
    & $py.Source -0p 2>&1 | Out-String | Write-Output
}

Section "FIREFOX"
$firefoxCandidates = @()
$firefoxCmd = Get-Command firefox -ErrorAction SilentlyContinue
if ($firefoxCmd) { $firefoxCandidates += $firefoxCmd.Source }
$firefoxCandidates += @(
    "$env:ProgramFiles\Mozilla Firefox\firefox.exe",
    "\${env:ProgramFiles(x86)}\Mozilla Firefox\firefox.exe"
)
$firefoxCandidates = $firefoxCandidates | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -Unique
if (-not $firefoxCandidates) {
    Write-Output "Firefox executable not found in PATH or standard install paths. Record actual path manually."
} else {
    foreach ($exe in $firefoxCandidates) {
        $v = (Get-Item -LiteralPath $exe).VersionInfo
        [pscustomobject]@{
            Path = $exe
            ProductVersion = $v.ProductVersion
            FileVersion = $v.FileVersion
        } | Format-List | Out-String | Write-Output
    }
}

Section "REPOSITORY"
try {
    Write-Output "HEAD:"
    git rev-parse HEAD 2>&1 | Out-String | Write-Output
    Write-Output "Working tree:"
    git status --short 2>&1 | Out-String | Write-Output
    foreach ($f in @(".python-version", ".node-version")) {
        if (Test-Path -LiteralPath $f) {
            Write-Output "$f = $((Get-Content -LiteralPath $f -Raw).Trim())"
        }
    }
} catch { Write-Output "Repository query ERROR: $($_.Exception.Message)" }

Section "SAFETY REMINDER"
Write-Output "This collector is read-only. It does not inspect or change runtime authorization state."
Write-Output "Keep execution_enabled=false; all Executors disabled; Production Credential Issuer disabled."
Write-Output "Do not paste tokens, private keys, complete user task content, or unrelated personal paths into the evidence record."
