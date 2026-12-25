param([int]$Slots)
$ErrorActionPreference = 'Stop'
try { $w = Invoke-RestMethod -Uri 'http://127.0.0.1:8790/api/workers' -TimeoutSec 30 } catch { Write-Output "ABORT: workers check failed: $_"; exit 1 }
$list = if ($w.workers) { $w.workers } else { $w }
if (@($list).Count -lt 1) { Write-Output "ABORT: no machines returned"; exit 1 }
$busy = @($list | Where-Object { $_.busy -gt 0 })
if ($busy.Count -gt 0) { Write-Output ("ABORT: busy: " + (($busy | ForEach-Object { $_.name + '=' + $_.busy }) -join ', ')); exit 1 }
Write-Output "all busy 0, local worker -> $Slots slots"
$r = Invoke-RestMethod -Uri 'http://127.0.0.1:8790/api/local-worker' -Method Post -ContentType 'application/json' -Body ("{""action"":""start"",""slots"":$Slots}") -TimeoutSec 60
Write-Output ($r | ConvertTo-Json -Compress)
