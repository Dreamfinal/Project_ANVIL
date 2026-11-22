# Python 3.10+ for a team member's machine: found, or installed after asking (winget). Shared by the worker
# installer (installer.ps1) and the AI tool's (aitool/install.ps1): installer.py / toolkit.py put it in where
# their marker says. The script around it has Ask, Fail, Say, Step, Refresh-Path, and $PyFor (what needs Python).
Step 'Python'
function Test-Python([string]$exe, [string[]]$pre) {
  try {
    $out = @(& $exe @pre -c "import sys; print(sys.executable); print(sys.version_info >= (3, 10))" 2>$null)
    if ($LASTEXITCODE -eq 0 -and $out.Count -ge 2 -and $out[1].Trim() -eq 'True') { return $out[0].Trim() }
  } catch {}
  return $null
}
function Find-Python {
  if ($env:ANVIL_PYTHON) { $p = Test-Python $env:ANVIL_PYTHON @(); if ($p) { return $p } }
  if (Get-Command py -ErrorAction SilentlyContinue) { $p = Test-Python 'py' @('-3'); if ($p) { return $p } }
  if (Get-Command python -ErrorAction SilentlyContinue) { $p = Test-Python 'python' @(); if ($p) { return $p } }
  $found = @(Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending)
  foreach ($f in $found) { $p = Test-Python $f.FullName @(); if ($p) { return $p } }
  return $null
}
$Py = Find-Python
if (-not $Py) {
  if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
    Start-Process 'https://www.python.org/downloads/windows/'
    Fail "เครื่องนี้ยังไม่มี Python และลงให้เองไม่ได้ (ไม่มี winget)`nลง Python 3.13 จากหน้าเว็บ python.org ที่เปิดให้ (ติ๊ก `"Add python.exe to PATH`") แล้วเปิดตัวติดตั้งนี้อีกครั้ง"
  }
  if (-not (Ask "เครื่องนี้ยังไม่มี Python`nลง Python 3.13 (จาก python.org ผ่าน winget ของ Windows) เลยไหม?")) { Fail "ต้องมี Python ก่อน $PyFor จึงทำงานได้" }
  Say 'กำลังลง Python 3.13 …'
  & winget install -e --id Python.Python.3.13 --scope user --silent --accept-package-agreements --accept-source-agreements
  Refresh-Path
  $Py = Find-Python
  if (-not $Py) { Fail 'ลง Python แล้วแต่ยังหาไม่เจอ ปิดหน้าต่างนี้แล้วเปิดตัวติดตั้งอีกครั้ง' }
}
Say "ใช้ $Py"
