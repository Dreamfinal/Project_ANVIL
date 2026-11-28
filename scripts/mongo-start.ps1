# Start the ANVIL MongoDB (single-node replica set) in the background.
# Data: <ANVIL>\data\db   Port: 27027 (separate from WCB)   Log: <ANVIL>\data\mongod.log
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$mongod = Join-Path $root ".runtime\mongodb\bin\mongod.exe"
$db = Join-Path $root "data\db"
$log = Join-Path $root "data\mongod.log"
$port = if ($env:ANVIL_MONGO_PORT) { $env:ANVIL_MONGO_PORT } else { "27027" }
# MongoDB's memory for data in GB (phase 7 item 155; server/anvil/db.py CACHE_GB): left to itself, about half the RAM
$cache = if ($env:ANVIL_MONGO_CACHE_GB) { $env:ANVIL_MONGO_CACHE_GB } else { "3" }

if (-not (Test-Path $mongod)) { throw "ไม่พบ $mongod (ดู README หัวข้อ MongoDB)" }
New-Item -ItemType Directory -Force $db | Out-Null

$busy = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
if ($busy) { Write-Output "MongoDB ของ ANVIL เปิดอยู่แล้วที่พอร์ต $port"; exit 0 }

Start-Process -FilePath $mongod -WindowStyle Hidden -ArgumentList @(
  "--replSet", "rs0", "--port", $port, "--bind_ip", "127.0.0.1",
  "--dbpath", "`"$db`"", "--logpath", "`"$log`"", "--logappend", "--wiredTigerCacheSizeGB", $cache
)
for ($i = 0; $i -lt 30; $i++) {
  Start-Sleep -Milliseconds 500
  if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) { Write-Output "MongoDB ของ ANVIL เปิดแล้วที่พอร์ต $port"; exit 0 }
}
throw "MongoDB ไม่ขึ้นภายใน 15 วินาที ดู $log"
