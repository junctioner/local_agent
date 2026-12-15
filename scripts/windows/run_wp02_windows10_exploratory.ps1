# WP02 Windows 10 x64 / NTFS compatibility exploration runner.
# NOT Windows 11 acceptance. Run from a local NTFS checkout; this script does not change machine policy.
$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$Artifacts = Join-Path $RepoRoot "artifacts\windows10-exploratory"
New-Item -ItemType Directory -Force -Path $Artifacts | Out-Null
$Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$Transcript = Join-Path $Artifacts "wp02-windows10-exploratory-$Stamp.log"
Start-Transcript -Path $Transcript -Force | Out-Null

try {
    Write-Host "=== WP02 Windows 10 Publisher Compatibility Exploration (NOT Windows 11 acceptance) ==="
    Write-Host "Repository: $RepoRoot"

    $OperatingSystem = Get-CimInstance Win32_OperatingSystem
    Write-Host "OS: $($OperatingSystem.Caption)"
    Write-Host "Version: $($OperatingSystem.Version)"
    Write-Host "Build: $($OperatingSystem.BuildNumber)"
    Write-Host "ProductType: $($OperatingSystem.ProductType)"

    if ($OperatingSystem.Caption -notmatch "Windows 10" -or [int]$OperatingSystem.ProductType -ne 1 -or [int]$OperatingSystem.BuildNumber -lt 19041) {
        throw "This exploratory runner requires Windows 10 client (build 19041 or later). Detected: $($OperatingSystem.Caption), version $($OperatingSystem.Version), build $($OperatingSystem.BuildNumber), ProductType $($OperatingSystem.ProductType)."
    }
    if ([Environment]::Is64BitOperatingSystem -ne $true) {
        throw "This exploratory runner requires 64-bit Windows."
    }

    $Root = [IO.Path]::GetPathRoot($RepoRoot)
    $DriveLetter = $Root.Substring(0, 1)
    $Disk = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$($DriveLetter):'"
    Write-Host "Repository volume: $($Disk.DeviceID), DriveType=$($Disk.DriveType), FileSystem=$($Disk.FileSystem)"
    if ([int]$Disk.DriveType -ne 3 -or $Disk.FileSystem -ne "NTFS") {
        throw "The repository must be on a local fixed NTFS volume."
    }

    $PythonVersion = & py -3.12 -c "import sys; print(sys.version.split()[0])"
    if ($LASTEXITCODE -ne 0) { throw "Python 3.12 is required. Install it and ensure the py launcher can find it." }
    $SqliteVersion = & py -3.12 -c "import sqlite3; print(sqlite3.sqlite_version)"
    if ($LASTEXITCODE -ne 0) { throw "Unable to query the Python SQLite runtime." }
    Write-Host "Python: $PythonVersion"
    Write-Host "SQLite: $SqliteVersion"

    $SqliteParts = $SqliteVersion.Split(".") | ForEach-Object { [int]$_ }
    $SqliteNumber = ($SqliteParts[0] * 1000000) + ($SqliteParts[1] * 1000) + $SqliteParts[2]
    if ($SqliteNumber -lt 3037000) {
        throw "SQLite 3.37.0+ is required by the WP02 Manifest."
    }

    Push-Location $RepoRoot
    try {
        Write-Host "=== Install hash-pinned canonicalization dependency ==="
        & py -3.12 -m pip install --require-hashes --only-binary=:all: -r requirements-canonicalization.txt
        if ($LASTEXITCODE -ne 0) { throw "Pinned dependency installation failed." }

        $Suites = @(
            "test_windows_native_path_guard.py",
            "test_windows_native_staging.py",
            "test_windows_wp02_staged_publisher.py"
        )
        foreach ($Suite in $Suites) {
            Write-Host "=== Running $Suite ==="
            & py -3.12 -m unittest discover -s tests -p $Suite -v
            if ($LASTEXITCODE -ne 0) { throw "Exploratory suite failed: $Suite" }
        }

        Write-Host "=== Windows 10 compatibility exploration completed; this is NOT Windows 11 acceptance ==="
        Write-Host "Transcript: $Transcript"
    }
    finally {
        Pop-Location
    }
}
catch {
    Write-Error $_
    Write-Host "Exploration failed. Preserve this transcript and the staging artifacts for diagnosis."
    Stop-Transcript | Out-Null
    exit 1
}
finally {
    if ($Host.Runspace -and $Host.Runspace.SessionStateProxy) {
        try { Stop-Transcript | Out-Null } catch {}
    }
}
