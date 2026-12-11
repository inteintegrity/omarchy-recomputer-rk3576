# Run as administrator only after WSL has been shut down.
param([string]$OutputDirectory = 'D:\rk3576\Omarchy\artifacts\2026-12-10-cleanup')
$ErrorActionPreference = 'Stop'
$reclaimOutput = [System.IO.Path]::GetFullPath($OutputDirectory)
if (-not $reclaimOutput.StartsWith('D:\rk3576\Omarchy\artifacts\',[System.StringComparison]::OrdinalIgnoreCase)) { throw 'Report path must stay in Omarchy artifacts' }
New-Item -ItemType Directory -Path $reclaimOutput -Force | Out-Null
$reclaimVhdPath = 'C:\Users\seeed\AppData\Local\wsl\{8d6b0942-a45b-4473-97c9-e180240b456a}\ext4.vhdx'
$reclaimResultPath = Join-Path $reclaimOutput 'vhd-reclaim-result.json'
$reclaimResult = [ordered]@{VhdPath=$reclaimVhdPath;Status='started';Started=(Get-Date).ToString('o')}
try {
    $reclaimAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    if (-not $reclaimAdmin) { throw 'Administrator rights are required for DiskPart compaction' }
    if ((Resolve-Path -LiteralPath $reclaimVhdPath).Path -ne $reclaimVhdPath) { throw 'Unexpected target path' }
    $reclaimDistro = Get-ItemProperty -LiteralPath 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss\{8d6b0942-a45b-4473-97c9-e180240b456a}'
    if ($reclaimDistro.DistributionName -ne 'archlinux') { throw 'WSL registry identity mismatch' }
    if ([System.IO.Path]::GetFullPath((Join-Path $reclaimDistro.BasePath 'ext4.vhdx')) -ne $reclaimVhdPath) { throw 'WSL backing disk mismatch' }
    if (Get-Process -Name vmmemWSL -ErrorAction SilentlyContinue) { throw 'WSL is still running; refusing offline compaction' }
    $reclaimLock = [System.IO.File]::Open($reclaimVhdPath,[System.IO.FileMode]::Open,[System.IO.FileAccess]::ReadWrite,[System.IO.FileShare]::None)
    $reclaimLock.Dispose()
    $reclaimResult.VhdBytesBefore = (Get-Item -LiteralPath $reclaimVhdPath).Length
    $reclaimResult.CFreeBytesBefore = (Get-PSDrive C).Free
    $reclaimResult.Status = 'compacting'
    $reclaimResult | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $reclaimResultPath -Encoding utf8
    $reclaimDiskpartScript = Join-Path $reclaimOutput 'compact-arch-diskpart.txt'
    @(
        ('select vdisk file="' + $reclaimVhdPath + '"'),
        'attach vdisk readonly',
        'compact vdisk',
        'detach vdisk',
        'exit'
    ) | Set-Content -LiteralPath $reclaimDiskpartScript -Encoding ascii
    $reclaimDiskpart = Start-Process -FilePath "$env:SystemRoot\System32\diskpart.exe" -ArgumentList @('/s',$reclaimDiskpartScript) -WindowStyle Hidden -Wait -PassThru -RedirectStandardOutput (Join-Path $reclaimOutput 'diskpart-compact.stdout.txt') -RedirectStandardError (Join-Path $reclaimOutput 'diskpart-compact.stderr.txt')
    $reclaimResult.DiskpartExitCode = $reclaimDiskpart.ExitCode
    if (Get-Command Get-DiskImage -ErrorAction SilentlyContinue) {
        $reclaimDiskState = Get-DiskImage -ImagePath $reclaimVhdPath -ErrorAction Stop
        if ($reclaimDiskState.Attached) {
            Dismount-DiskImage -ImagePath $reclaimVhdPath -ErrorAction Stop
        }
        $reclaimResult.Detached = -not (Get-DiskImage -ImagePath $reclaimVhdPath).Attached
    }
    $reclaimResult.VhdBytesAfter = (Get-Item -LiteralPath $reclaimVhdPath).Length
    $reclaimResult.CFreeBytesAfter = (Get-PSDrive C).Free
    $reclaimResult.ReclaimedBytes = $reclaimResult.VhdBytesBefore - $reclaimResult.VhdBytesAfter
    if ($reclaimDiskpart.ExitCode -ne 0) { throw 'DiskPart reported an error; inspect logs' }
    if ($reclaimResult.ReclaimedBytes -le 0) { throw 'Compaction completed without reclaiming file space; inspect logs' }
    $reclaimResult.Status = 'completed'
} catch {
    $reclaimResult.Status = 'failed'
    $reclaimResult.Error = $_.Exception.Message
} finally {
    $reclaimResult.Finished = (Get-Date).ToString('o')
    $reclaimResult | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $reclaimResultPath -Encoding utf8
}
if ($reclaimResult.Status -ne 'completed') { exit 1 }
