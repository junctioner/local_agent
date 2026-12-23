param(
  [string]$ExtensionId,
  [string]$RepositoryRoot = (Split-Path -Parent $PSScriptRoot)
)

$ErrorActionPreference = "Stop"
$hostName = "com.junctioner.clea"
$hostDirectory = Join-Path $RepositoryRoot "host"
$hostScript = Join-Path $hostDirectory "clea_native_host.py"
$launcher = Join-Path $hostDirectory "clea_native_host.cmd"
$nativeManifest = Join-Path $hostDirectory "clea_native_host.json"
$extensionManifestPath = Join-Path $RepositoryRoot "manifest.json"

if (-not (Test-Path -LiteralPath $hostScript -PathType Leaf)) {
  throw "Native Host script not found: $hostScript"
}
if (-not (Test-Path -LiteralPath $extensionManifestPath -PathType Leaf)) {
  throw "Extension manifest not found: $extensionManifestPath"
}

$extensionManifest = Get-Content -LiteralPath $extensionManifestPath -Raw | ConvertFrom-Json
$manifestExtensionId = $extensionManifest.browser_specific_settings.gecko.id
if (-not ($manifestExtensionId -is [string]) -or [string]::IsNullOrWhiteSpace($manifestExtensionId)) {
  throw "A fixed browser_specific_settings.gecko.id is required in manifest.json."
}
if ($ExtensionId -and $ExtensionId -ne $manifestExtensionId) {
  throw "Extension ID mismatch. manifest.json declares '$manifestExtensionId', but '$ExtensionId' was supplied."
}
$ExtensionId = $manifestExtensionId

# Validate the exact interpreter before writing the launcher, manifest, or registry.
$pythonLauncher = Get-Command "py.exe" -ErrorAction SilentlyContinue
if (-not $pythonLauncher) {
  throw "Python Launcher (py.exe) was not found. Install Python 3.12 with the Python Launcher, then rerun this script."
}

try {
  $pythonVersionOutput = & $pythonLauncher.Source -3.12 --version 2>&1
  $pythonVersionExitCode = $LASTEXITCODE
}
catch {
  throw "Python 3.12 could not be started through py.exe. Install Python 3.12 and rerun this script. Details: $_"
}

$pythonVersionText = ($pythonVersionOutput | Out-String).Trim()
if ($pythonVersionExitCode -ne 0 -or $pythonVersionText -notmatch '^Python 3\.12(?:\.\d+)?(?:\s|$)') {
  throw "Python 3.12 is required. 'py -3.12 --version' returned '$pythonVersionText' (exit code $pythonVersionExitCode). No files or registry entries were written."
}

@'
@echo off
py -3.12 "%~dp0clea_native_host.py"
'@ | Set-Content -LiteralPath $launcher -Encoding Ascii

$manifest = [ordered]@{
  name = $hostName
  description = "CLEA Native Messaging Host (receive/query only; execution disabled)"
  path = $launcher
  type = "stdio"
  allowed_extensions = @($ExtensionId)
}
$manifestJson = $manifest | ConvertTo-Json -Depth 5
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($nativeManifest, $manifestJson, $utf8NoBom)

$registryPath = "HKCU:\Software\Mozilla\NativeMessagingHosts\$hostName"
New-Item -Path $registryPath -Force | Out-Null
Set-Item -Path $registryPath -Value $nativeManifest

Write-Host "CLEA Native Host registered for the current Windows user."
Write-Host "Extension ID: $ExtensionId (read from manifest.json)"
Write-Host "Python: $pythonVersionText"
Write-Host "Host manifest: $nativeManifest"
Write-Host "Registry key: $registryPath"
Write-Host "Capabilities: health_check, task_submit, task_query, task_result_query; execution remains disabled."
