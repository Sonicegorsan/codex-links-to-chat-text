param([string]$Python = 'python', [Parameter(Mandatory=$true)][string]$Node,
      [Parameter(Mandatory=$true)][string]$CdpPortFile, [string]$Codex,
      [string]$Executable, [string]$PackageName, [string]$UserDataPath)
$ErrorActionPreference = 'Stop'
$arguments = @((Join-Path $PSScriptRoot 'install.py'), '--node', $Node, '--cdp-port-file', $CdpPortFile)
if ($Codex) { $arguments += @('--codex', $Codex) }
if ($Executable) { $arguments += @('--app-exe', $Executable) }
if ($PackageName) { $arguments += @('--appx-package', $PackageName) }
if ($UserDataPath) { $arguments += @('--user-data', $UserDataPath) }
& $Python @arguments
exit $LASTEXITCODE
