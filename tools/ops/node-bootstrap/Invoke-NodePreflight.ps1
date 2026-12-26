# Read-only inventory preflight. No install, enrollment, configuration or network.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)]
    [ValidatePattern('^kueper-node-[0-9]{2,3}$')]
    [string]$NodeId,

    [Parameter(Mandatory=$true)]
    [ValidateSet('management','ci','asset','cpu-render','gpu','archive')]
    [string]$Role
)

$ErrorActionPreference = 'Stop'
$manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'manifest.json') -Raw | ConvertFrom-Json
$os = Get-CimInstance -ClassName Win32_OperatingSystem
$computer = Get-CimInstance -ClassName Win32_ComputerSystem
$processors = @(Get-CimInstance -ClassName Win32_Processor)
$drive = Get-CimInstance -ClassName Win32_LogicalDisk -Filter ("DeviceID='" + $os.SystemDrive + "'")
$ramGiB = [math]::Round($computer.TotalPhysicalMemory / 1GB, 2)
$secureBoot = $null
$tpmPresent = $null
$tpmReady = $null
$tpmSpec = $null

try { $secureBoot = [bool](Confirm-SecureBootUEFI -ErrorAction Stop) } catch { }
try {
    $tpm = Get-Tpm -ErrorAction Stop
    $tpmPresent = [bool]$tpm.TpmPresent
    $tpmReady = [bool]$tpm.TpmReady
} catch { }
try {
    $tpmInfo = Get-CimInstance -Namespace root\CIMV2\Security\MicrosoftTpm -ClassName Win32_Tpm
    $tpmSpec = [string]$tpmInfo.SpecVersion
} catch { }

$roleConfig = $manifest.roles.PSObject.Properties[$Role].Value
$build = [int]$os.BuildNumber
$checks = [ordered]@{
    windows_11_build = ($build -ge 22000 -and [int]$os.ProductType -eq 1)
    architecture_64bit = [Environment]::Is64BitOperatingSystem
    ram_recommendation_met = ($ramGiB -ge $roleConfig.recommended_ram_gib)
    secure_boot_enabled = $secureBoot
    tpm_present = $tpmPresent
    tpm_ready = $tpmReady
    tpm_2_reported = $(if ($null -eq $tpmSpec) { $null } else { $tpmSpec -match '^2\.0(?:,|$)' })
}

# Do not emit machine serials, MAC/IP addresses, logged-in users or secrets.
[ordered]@{
    schema_version = '0.1.0'
    requested_node_id = $NodeId
    requested_role = $Role
    captured_utc = [DateTime]::UtcNow.ToString('o')
    os_caption = [string]$os.Caption
    os_build = $build
    manufacturer = [string]$computer.Manufacturer
    model = [string]$computer.Model
    cpu = @($processors | ForEach-Object {
        [ordered]@{ name = [string]$_.Name; cores = $_.NumberOfCores; logical_processors = $_.NumberOfLogicalProcessors }
    })
    ram_gib = $ramGiB
    system_drive_free_gib = $(if ($drive) { [math]::Round($drive.FreeSpace / 1GB, 2) } else { $null })
    checks = $checks
    state = 'quarantine-review-required'
    production_ready = $false
} | ConvertTo-Json -Depth 6
