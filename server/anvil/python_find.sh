# Python 3.10+ for a team member's Mac: found, or installed after asking (Homebrew, or python.org's package).
# Shared by the worker installer (installer_mac.sh) and the AI tool's (aitool/install_mac.sh): installer.py /
# toolkit.py put it in where their marker says. The script around it has ask, fail, say, step, $PY_FOR (what
# needs Python) and $PYTHON_PKG.
step 'Python'
test_python() {  # prints the interpreter's own path when it is 3.10 or newer
  "$1" -c 'import sys; assert sys.version_info >= (3, 10); print(sys.executable)' 2>/dev/null
}
find_python() {
  local c p
  for c in "${ANVIL_PYTHON:-}" python3.13 python3.12 python3.11 python3.10 /opt/homebrew/bin/python3 /usr/local/bin/python3 \
           /Library/Frameworks/Python.framework/Versions/3.1*/bin/python3 python3; do
    [ -z "$c" ] && continue
    c=$(command -v "$c" 2>/dev/null) || continue
    # /usr/bin/python3 without the developer tools only opens Apple's "install tools" window
    if [ "$c" = /usr/bin/python3 ] && ! xcode-select -p >/dev/null 2>&1; then continue; fi
    p=$(test_python "$c") && { printf '%s' "$p"; return 0; }
  done
  return 1
}
PY=$(find_python)
if [ -z "$PY" ]; then
  if command -v brew >/dev/null 2>&1; then
    ask "เครื่องนี้ยังไม่มี Python 3.10 ขึ้นไป · ลง Python 3.13 ด้วย Homebrew เลยไหม?" || fail "ต้องมี Python ก่อน $PY_FOR จึงทำงานได้"
    brew install python@3.13 || fail 'ลง Python ด้วย Homebrew ไม่สำเร็จ'
  else
    ask "เครื่องนี้ยังไม่มี Python 3.10 ขึ้นไป · ลง Python 3.13 จาก python.org เลยไหม? (Mac จะถามรหัสผ่านเครื่องของคุณ พิมพ์เองในหน้าต่างนี้ ตัวอักษรจะไม่ขึ้นตอนพิมพ์)" ||
      fail "ต้องมี Python ก่อน $PY_FOR จึงทำงานได้"
    pkg="${TMPDIR:-/tmp}/anvil-python.pkg"
    say 'กำลังโหลด Python 3.13 …'
    if ! curl -fL --max-time 600 -o "$pkg" "$PYTHON_PKG"; then
      open 'https://www.python.org/downloads/macos/' 2>/dev/null
      fail 'โหลด Python ไม่ได้ · ลง Python 3.13 จากหน้า python.org ที่เปิดให้ แล้วรันตัวติดตั้งนี้อีกครั้ง'
    fi
    sudo installer -pkg "$pkg" -target / || fail 'ลง Python ไม่สำเร็จ'
    rm -f "$pkg"
  fi
  PY=$(find_python) || fail 'ลง Python แล้วแต่ยังหาไม่เจอ ปิดหน้าต่างนี้แล้วรันตัวติดตั้งอีกครั้ง'
fi
say "ใช้ $PY"
