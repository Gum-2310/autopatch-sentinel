<#
.SYNOPSIS  Collects patch/health status on a Windows server and reports it to the AutoPatch API.
.EXAMPLE   .\Get-PatchCompliance.ps1 -ApiUrl http://autopatch-api:8000
#>
param(
    [Parameter(Mandatory)][string]$ApiUrl,
    [switch]$Patched
)
$ErrorActionPreference = 'Stop'

$session  = New-Object -ComObject Microsoft.Update.Session
$searcher = $session.CreateUpdateSearcher()
$result   = $searcher.Search("IsInstalled=0 and Type='Software'")
$pending  = $result.Updates.Count
$security = 0
foreach ($u in $result.Updates) {
    foreach ($c in $u.Categories) { if ($c.Name -match 'Security|Critical') { $security++; break } }
}

$os      = Get-CimInstance Win32_OperatingSystem
$disk    = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
$usedPct = [math]::Round((($disk.Size - $disk.FreeSpace) / $disk.Size) * 100, 1)
$uptime  = [int]((Get-Date) - $os.LastBootUpTime).TotalSeconds
$reboot  = Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired'

$body = @{
    hostname = $env:COMPUTERNAME; os_family = 'windows'
    pending_updates = $pending; pending_security = $security
    disk_used_pct = $usedPct; uptime_seconds = $uptime
    reboot_required = [bool]$reboot; patched_now = [bool]$Patched
} | ConvertTo-Json

Invoke-RestMethod -Uri "$ApiUrl/hosts/report" -Method Post -Body $body -ContentType 'application/json'
