# เปิด ANVIL ทั้งชุดบนเครื่องนี้: ฐานข้อมูล (MongoDB 27027) → Server (8790 ซึ่งเปิดทางเชื่อมทีมและเครื่องทำงานของเครื่องนี้เอง) → หน้า editor (5173)
# ตัวไหนเปิดอยู่แล้วก็ข้ามไป ดับเบิลคลิกซ้ำได้ไม่เสียหาย
#   ไอคอน "เปิด ANVIL" บนหน้าจอ: powershell -File start-anvil.ps1           (บอกผลเป็นหน้าต่าง แล้วเปิดหน้า editor)
#   ตอนเปิดเครื่อง (Startup):        powershell -File start-anvil.ps1 -AtLogon (เงียบ ดูผลใน data\start-anvil.log)
# ทุกตัวเปิดผ่าน WMI จึงไม่อยู่ใต้แอปไหน: 11 พ.ย. 2569 ANVIL ดับสองรอบเพราะถูกเปิดจากในแอป Codex / Claude แล้วแอปนั้นอัปเดตตัวเอง
param([switch]$AtLogon)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$data = Join-Path $root "data"
$log = Join-Path $data "start-anvil.log"
New-Item -ItemType Directory -Force $data | Out-Null

function Note($text) { Add-Content -Path $log -Value ("{0:yyyy-MM-dd HH:mm:ss} {1}" -f (Get-Date), $text) -Encoding utf8 }
# ฟังอยู่ที่ที่อยู่ที่ ANVIL ใช้ (127.0.0.1 หรือทุกที่อยู่) เท่านั้น: การส่งต่อพอร์ตของ Windows (netsh portproxy) ที่ฟัง
# 10.0.0.29:8790 แล้วส่งเข้า 127.0.0.1:8790 ให้เครื่องในวงแลนเข้าถึงได้ ไม่ใช่โปรแกรมอื่นแย่งพอร์ต (12 พ.ย. 2569: เคยขึ้นว่า
# "พอร์ต 8790 มีโปรแกรมอื่นใช้อยู่" แล้ว Server ไม่เปิด)
function Listening($port) {
  [bool](Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue |
    Where-Object { $_.LocalAddress -in @("127.0.0.1", "0.0.0.0", "::", "::1") })
}
function Spawn($cmd) {
  $r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = $cmd; CurrentDirectory = $root }
  if ($r.ReturnValue -ne 0) { throw "Windows ไม่ยอมเปิด (รหัส $($r.ReturnValue))" }
}
function WaitUntil([scriptblock]$ok, $seconds) {
  $end = (Get-Date).AddSeconds($seconds)
  while ((Get-Date) -lt $end) { if (& $ok) { return $true }; Start-Sleep -Milliseconds 500 }
  return $false
}
function Health {
  try { return (Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 "http://127.0.0.1:8790/api/health").Content | ConvertFrom-Json } catch { return $null }
}

$lines = @()
$allOk = $true
function Step($name, $port, [scriptblock]$start, [scriptblock]$ready, $seconds) {
  if (& $ready) { $script:lines += "✓ $name เปิดอยู่แล้ว"; Note "$name เปิดอยู่แล้ว"; return }
  try {
    & $start
    if (WaitUntil $ready $seconds) { $script:lines += "✓ $name เปิดแล้ว"; Note "$name เปิดแล้ว" }
    else { $script:lines += "✗ $name ไม่ขึ้นภายใน $seconds วินาที"; $script:allOk = $false; Note "$name ไม่ขึ้นภายใน $seconds วินาที" }
  } catch {
    $script:lines += "✗ $name เปิดไม่ได้: $($_.Exception.Message)"; $script:allOk = $false; Note "$name เปิดไม่ได้: $($_.Exception.Message)"
  }
}

Note ("เริ่ม" + $(if ($AtLogon) { " (ตอนเปิดเครื่อง)" } else { "" }))
if (-not $AtLogon) { Write-Host "กำลังเปิด ANVIL (ฐานข้อมูล, Server, หน้า editor) ใช้เวลาไม่เกิน 3 นาที อย่าเพิ่งปิดหน้าต่างนี้" }
if ($AtLogon) {
  # ตอนเพิ่งเปิดเครื่อง เน็ตอาจยังไม่มา ทางเชื่อมทีมต้องใช้เน็ต: รอสูงสุด 2 นาที
  WaitUntil { [System.Net.NetworkInformation.NetworkInterface]::GetIsNetworkAvailable() } 120 | Out-Null
}

$mongod = Join-Path $root ".runtime\mongodb\bin\mongod.exe"
Step "ฐานข้อมูล" 27027 {
  if (-not (Test-Path $mongod)) { throw "ไม่พบ $mongod" }
  Spawn "`"$mongod`" --replSet rs0 --port 27027 --bind_ip 127.0.0.1 --dbpath `"$data\db`" --logpath `"$data\mongod.log`" --logappend --wiredTigerCacheSizeGB $(if ($env:ANVIL_MONGO_CACHE_GB) { $env:ANVIL_MONGO_CACHE_GB } else { '4' })"
} { Listening 27027 } 60

$python = Join-Path $root "server\.venv\Scripts\python.exe"
Step "Server" 8790 {
  if (Listening 8790) { throw "พอร์ต 8790 มีโปรแกรมอื่นใช้อยู่" }
  Spawn "cmd.exe /c set PYTHONIOENCODING=utf-8&& `"$python`" `"$root\server\run_api.py`" >> `"$data\server-out.log`" 2>> `"$data\server-err.log`""
} { $h = Health; [bool]($h -and $h.ok -and $h.db) } 60

$node = (Get-Command node -ErrorAction SilentlyContinue).Source
if (-not $node) { $node = "C:\Program Files\nodejs\node.exe" }
Step "หน้า editor" 5173 {
  Spawn "`"$node`" `"$root\editor\node_modules\vite\bin\vite.js`" `"$root\editor`""
} { Listening 5173 } 40

Note ($lines -join " · ")

if (-not $AtLogon) {
  Add-Type -AssemblyName System.Windows.Forms
  $title = if ($allOk) { "ANVIL พร้อมใช้" } else { "ANVIL เปิดไม่ครบ" }
  $extra = if ($allOk) { "`n`nเครื่องในทีมจะต่อกลับมาเองภายในราว 1 นาที" } else { "`n`nดูรายละเอียดใน $log" }
  $icon = if ($allOk) { [System.Windows.Forms.MessageBoxIcon]::Information } else { [System.Windows.Forms.MessageBoxIcon]::Warning }
  [System.Windows.Forms.MessageBox]::Show(($lines -join "`n") + $extra, $title, [System.Windows.Forms.MessageBoxButtons]::OK, $icon) | Out-Null
  if (Listening 5173) { Start-Process "http://localhost:5173" }
}
