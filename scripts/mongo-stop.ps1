# Stop the ANVIL MongoDB cleanly (only the mongod that uses ANVIL's data folder).
$root = Split-Path -Parent $PSScriptRoot
$mongod = Join-Path $root ".runtime\mongodb\bin\mongod.exe"
$procs = Get-CimInstance Win32_Process -Filter "Name='mongod.exe'" | Where-Object { $_.ExecutablePath -eq $mongod }
if (-not $procs) { Write-Output "MongoDB ของ ANVIL ไม่ได้เปิดอยู่"; exit 0 }
foreach ($p in $procs) { Stop-Process -Id $p.ProcessId; Write-Output "ปิด mongod pid $($p.ProcessId) แล้ว" }
