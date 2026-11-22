# ANVIL: the AI tool's installer for Windows (phase 7 item 189 step 5). toolkit.py puts the worker installer's
# launcher in front (cmd.exe runs the PowerShell below the marker) and the shared part that finds Python
# (anvil/python_find.ps1) where its marker is; __MODE__ is setup (ติดตั้ง) or uninstall (ถอนการติดตั้ง).
# The same file for every member: their ticket is in เริ่ม.json beside it. Everything after Python is
# anvil_mcp.py --setup / --uninstall (the same on a Mac). Windows PowerShell 5.1.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}
try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch {}

$Mode  = '__MODE__'
$Here  = Split-Path -Parent $env:ANVIL_SELF   # the unzipped folder (the launcher says which file it is)
$Auto  = [bool]$env:ANVIL_INSTALL_YES         # tests: answer yes, no windows
$PyFor = 'เครื่องมือ AI'                       # python_find.ps1: what needs Python

Add-Type -AssemblyName System.Windows.Forms
function Ask([string]$text) {
  if ($Auto) { return $true }
  return [System.Windows.Forms.MessageBox]::Show($text, 'ANVIL', 'YesNo', 'Question') -eq 'Yes'
}
function Say([string]$text) { Write-Host $text }
function Step([string]$text) { Write-Host ''; Write-Host "== $text" -ForegroundColor Cyan }
function Fail([string]$text) {
  Write-Host ''
  Write-Host "X $text" -ForegroundColor Red
  if (-not $Auto) { [System.Windows.Forms.MessageBox]::Show($text, 'ANVIL', 'OK', 'Error') | Out-Null }
  exit 1
}
function Refresh-Path {
  $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}

if (-not (Test-Path (Join-Path $Here 'anvil_mcp.py'))) {
  Fail "ไม่เจอไฟล์ของชุดเครื่องมือในโฟลเดอร์นี้ ($Here)`nแตก zip ทั้งโฟลเดอร์ก่อน (คลิกขวาที่ zip → Extract All) แล้วเปิดตัวติดตั้งในโฟลเดอร์ที่แตกออกมา"
}

__FIND_PYTHON__

Step ($(if ($Mode -eq 'setup') { 'ติดตั้งเครื่องมือ AI' } else { 'ถอนการติดตั้งเครื่องมือ AI' }))
$old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
if ($Mode -eq 'setup') {
  & $Py (Join-Path $Here 'anvil_mcp.py') --setup $Here
} else {
  & $Py (Join-Path $Here 'anvil_mcp.py') --uninstall
}
$rc = $LASTEXITCODE
$ErrorActionPreference = $old
exit $rc
