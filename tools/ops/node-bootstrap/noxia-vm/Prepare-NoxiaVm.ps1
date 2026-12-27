[CmdletBinding(SupportsShouldProcess=$true)]
param(
 [ValidateSet('Preflight','StageHyperV','CreateVm')][string]$Mode='Preflight',
 [switch]$MaintenanceApproved
)
$ErrorActionPreference='Stop'
$root='C:\ProgramData\SentinelX\workspace\KUEPER'
$vmName='KUEPER-NOXIA-Test-01'
$vmRoot=Join-Path $root 'vms'
$vmPath=Join-Path $vmRoot $vmName
$isoDir=Join-Path $root 'install-media-v0.1.0\ubuntu-server-24.04.5-v0.1.0'
$iso=Join-Path $isoDir 'ubuntu-24.04.5-live-server-amd64.iso'
$expected='97f3d7ffb032c3eb3b23d2c8be9cc76e60c2c1f2c0146ba5ba9fe01cafae0fd8'
function Get-PendingReboot {
 (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending') -or
 (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired')
}
function Get-ActiveWork {
 $tasks=@(Get-ScheduledTask | Where-Object {$_.TaskName -like 'KUEPER*' -and $_.State -eq 'Running'})
 $processes=@(Get-Process -Name blender,ffmpeg,node -ErrorAction SilentlyContinue)
 [pscustomobject]@{Tasks=$tasks.Count;Processes=$processes.Count}
}
$hv=Get-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V-All
$active=Get-ActiveWork
$freeRam=[math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB,1)
$freeDisk=[math]::Round((Get-PSDrive C).Free/1GB,1)
$sentinel=Get-CimInstance Win32_Service -Filter "Name='SentinelX'"
$receipt=Join-Path $isoDir 'receipt.json'
$isoReady=$false
if((Test-Path $iso) -and (Test-Path $receipt)){
 $r=Get-Content -LiteralPath $receipt -Raw | ConvertFrom-Json
 $isoReady=($r.SignatureVerified -eq $true -and $r.SHA256 -eq $expected)
}
$status=[pscustomobject]@{Mode=$Mode;HyperV=[string]$hv.State;RebootPending=(Get-PendingReboot);ActiveTasks=$active.Tasks;ActiveProcesses=$active.Processes;FreeRamGiB=$freeRam;FreeDiskGiB=$freeDisk;SentinelRunning=($sentinel.State -eq 'Running');SentinelAutoStart=($sentinel.StartMode -eq 'Auto');IsoReceiptReady=$isoReady;ExistingVMDirectory=(Test-Path $vmPath)}
$status | ConvertTo-Json
if($Mode -eq 'Preflight'){return}
if(!$MaintenanceApproved){throw 'Separate controlled maintenance approval required'}
if($status.RebootPending){throw 'Existing pending Windows reboot: defer feature setup'}
if(!$status.SentinelRunning -or !$status.SentinelAutoStart){throw 'Sentinel recovery gate failed'}
if($active.Tasks -or $active.Processes){throw 'Active work: drain before proceeding'}
if($freeDisk -lt 80 -or $freeRam -lt 6){throw 'Insufficient free host resources'}
if($Mode -eq 'StageHyperV'){
 if($hv.State -eq 'Enabled'){return}
 if($hv.State -ne 'Disabled'){throw 'Unexpected Hyper-V state'}
 if($PSCmdlet.ShouldProcess('Windows optional feature Microsoft-Hyper-V','Enable without restart')){
  Enable-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V -All -NoRestart
 }
 return
}
if($hv.State -ne 'Enabled'){throw 'Hyper-V must be installed and reboot completed first'}
if(!$isoReady){throw 'Verified Ubuntu ISO receipt not available'}
if((Get-FileHash -LiteralPath $iso -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected){throw 'ISO hash mismatch'}
Import-Module Hyper-V -ErrorAction Stop
if((Get-VM -Name $vmName -ErrorAction SilentlyContinue) -or (Test-Path $vmPath)){throw 'VM already exists or partial creation; no overwrite'}
if(!$PSCmdlet.ShouldProcess($vmName,'Create powered-off Generation 2 VM, no network adapter')){return}
New-Item -ItemType Directory -Path $vmPath -Force | Out-Null
$vhd=Join-Path $vmPath 'system.vhdx'
New-VHD -Path $vhd -SizeBytes 64GB -Dynamic | Out-Null
New-VM -Name $vmName -Path $vmPath -Generation 2 -MemoryStartupBytes 4GB -VHDPath $vhd | Out-Null
Set-VM -Name $vmName -AutomaticStartAction Nothing -AutomaticStopAction ShutDown -CheckpointType ProductionOnly
Set-VMMemory -VMName $vmName -DynamicMemoryEnabled $false -StartupBytes 4GB
Set-VMProcessor -VMName $vmName -Count 2
Get-VMNetworkAdapter -VMName $vmName | Remove-VMNetworkAdapter
Set-VMFirmware -VMName $vmName -EnableSecureBoot On -SecureBootTemplate MicrosoftUEFICertificateAuthority
$dvd=Add-VMDvdDrive -VMName $vmName -Path $iso -Passthru
Set-VMFirmware -VMName $vmName -FirstBootDevice $dvd
if((Get-VMNetworkAdapter -VMName $vmName).Count -ne 0){throw 'Unexpected VM network adapter'}
if((Get-VM -Name $vmName).State -ne 'Off'){throw 'Unexpected VM state'}
Get-VM -Name $vmName | Select-Object Name,State,Generation,ProcessorCount,MemoryStartup,AutomaticStartAction | ConvertTo-Json
