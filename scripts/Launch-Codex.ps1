param([string]$Executable, [switch]$Appx, [string]$PackageName = '*Codex*', [string]$UserDataPath, [string]$CodexHome)
$ErrorActionPreference = 'Stop'
# Run only after the user has closed Codex. Never kill/restart an active app.
if (Get-Process -Name Codex,ChatGPT -ErrorAction SilentlyContinue) {
    throw 'Close Codex/ChatGPT yourself first; a running instance can ignore launch flags.'
}
$flags = '--remote-debugging-address=127.0.0.1 --remote-debugging-port=0'
if ($UserDataPath) {
    if ($UserDataPath.Contains('"')) { throw 'Invalid profile path' }
    $env:CODEX_ELECTRON_USER_DATA_PATH = $UserDataPath
    $flags += ' --user-data-dir="' + $UserDataPath + '"'
}
if ($CodexHome) { $env:CODEX_HOME = $CodexHome }
if ($Executable) {
    if (!(Test-Path -LiteralPath $Executable -PathType Leaf)) { throw 'Executable not found' }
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
[CodexPackageLaunch]::Start($aumid,$flags)
