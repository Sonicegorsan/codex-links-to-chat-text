param([string]$Executable, [switch]$Appx, [string]$PackageName = '*Codex*', [string]$UserDataPath, [string]$CodexHome,
      [ValidateRange(1,65535)][int]$CdpPort = 9230, [string]$CdpPortFile)
$ErrorActionPreference = 'Stop'
# Run only after the user has closed Codex. Never kill/restart an active app.
$running = @(Get-Process -Name Codex,ChatGPT -ErrorAction SilentlyContinue | Where-Object {
    if ($Executable) { $_.Path -and [IO.Path]::GetFullPath($_.Path) -ieq [IO.Path]::GetFullPath($Executable) }
    else { $_.Path -and $_.Path -notmatch '\\resources\\codex\.exe$' }
})
if ($running.Count -gt 0) {
    throw 'Close Codex/ChatGPT yourself first; a running instance can ignore launch flags.'
}
# Port 0 sets navigator.webdriver in Chromium and can affect manual login.
# Never override that browser property; choose an explicit loopback port.
$listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, $CdpPort)
$listener.ExclusiveAddressUse = $true
try { $listener.Start() }
catch { throw "Loopback CDP port $CdpPort is unavailable. Choose another -CdpPort and matching discovery file." }
finally { $listener.Stop() }
if (!$CdpPortFile) {
    if (!$UserDataPath) { throw 'Specify -UserDataPath or -CdpPortFile for fixed-port discovery.' }
    $CdpPortFile = Join-Path $UserDataPath 'CDP-Port'
}
if ([IO.Path]::GetFileName($CdpPortFile) -ieq 'DevToolsActivePort') {
    throw 'DevToolsActivePort is managed by Chromium. Use a separate CDP-Port file.'
}
$flags = "--remote-debugging-address=127.0.0.1 --remote-debugging-port=$CdpPort"
if ($UserDataPath) {
    if ($UserDataPath.Contains('"')) { throw 'Invalid profile path' }
    $env:CODEX_ELECTRON_USER_DATA_PATH = $UserDataPath
    $flags += ' --user-data-dir="' + $UserDataPath + '"'
}
if ($CodexHome) { $env:CODEX_HOME = $CodexHome }
function Save-CdpPort {
    $path = [IO.Path]::GetFullPath($CdpPortFile)
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($path)) | Out-Null
    $tempPath = $path + '.' + [Guid]::NewGuid().ToString('N') + '.tmp'
    [IO.File]::WriteAllText($tempPath, ([string]$CdpPort + "`n"), [Text.UTF8Encoding]::new($false))
    Move-Item -LiteralPath $tempPath -Destination $path -Force
    Write-Host "CDP port file: $path. Configure CODEX_FRAGMENT_CDP_PORT_FILE to this exact file; verify the endpoint after launch."
}
if ($Executable) {
    if (!(Test-Path -LiteralPath $Executable -PathType Leaf)) { throw 'Executable not found' }
    Save-CdpPort
    Start-Process -FilePath $Executable -ArgumentList $flags
    return
}
if (!$Appx) { throw 'Specify -Executable or -Appx' }
$packages = @(Get-AppxPackage -Name $PackageName)
if ($packages.Count -ne 1) { throw 'Expected one package. Specify an exact -PackageName.' }
$package = $packages[0]
$manifest = Get-AppxPackageManifest -Package $package.PackageFullName
$apps = @($manifest.Package.Applications.Application)
if ($apps.Count -ne 1) { throw 'Package has multiple applications; select one manually.' }
$aumid = $package.PackageFamilyName + '!' + $apps[0].Id
# Windows activation can pass arguments; whether a particular Codex package
# forwards Electron flags must be checked using doctor after this launch.
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
[ComImport, Guid("2e941141-7f97-4756-ba1d-9decde894a3d"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IApplicationActivationManager {
 [PreserveSig] int ActivateApplication([MarshalAs(UnmanagedType.LPWStr)] string id, [MarshalAs(UnmanagedType.LPWStr)] string arguments, uint options, out uint pid);
}
public static class CodexPackageLaunch {
 public static uint Start(string id, string args) {
  var type=Type.GetTypeFromCLSID(new Guid("45BA127D-10A8-46EA-8AB7-56EA9078943C"));
  var manager=(IApplicationActivationManager)Activator.CreateInstance(type);
  uint pid; int hr=manager.ActivateApplication(id,args,0,out pid);
  Marshal.ThrowExceptionForHR(hr); return pid;
 }
}
'@
Save-CdpPort
[CodexPackageLaunch]::Start($aumid,$flags)
