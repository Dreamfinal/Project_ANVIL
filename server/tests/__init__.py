"""The tests package. Importing it (python -m unittest tests.…) ties every program the tests start to the test run:
when the test run ends, however it ends, Windows closes them too.

Why (25 Nov 2026): three test runs of 22 Nov were cut mid-way (the test program killed, no tearDown ran), and the
Server copies they had started (run_api.py on a test port) stayed open for two and a half days, asking their test
databases every 10 s, until 25 Nov 01:57, through the night of Part 1's live run. A normal end already closes them
(tearDown kills each one, and the venv's python.exe takes its own child along); this covers the cut-off end.

How: the test program puts itself in a Windows job object that closes everything in it when its last handle goes
(JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE). The handle is this module's and is not inherited, so it goes when the test
program goes. Everything the tests start joins the job by itself. BREAKAWAY_OK lets a program that asks to leave
(anvil/db.py starts mongod with CREATE_BREAKAWAY_FROM_JOB, so a database the tests start stays up) still leave."""

import sys

JOB = None  # the job's handle: kept open for as long as the test program runs

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    class _Basic(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                    ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                    ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD)]

    class _Io(ctypes.Structure):
        _fields_ = [(n, ctypes.c_uint64) for n in ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                                                  "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]

    class _Extended(ctypes.Structure):
        _fields_ = [("BasicLimitInformation", _Basic), ("IoInfo", _Io), ("ProcessMemoryLimit", ctypes.c_size_t),
                    ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                    ("PeakJobMemoryUsed", ctypes.c_size_t)]

    _EXTENDED_LIMITS = 9  # JobObjectExtendedLimitInformation
    _KILL_ON_JOB_CLOSE = 0x2000
    _BREAKAWAY_OK = 0x800

    def _tie_to_this_run():
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateJobObjectW.restype = wintypes.HANDLE
        k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        job = k32.CreateJobObjectW(None, None)
        if not job:
            raise OSError(ctypes.get_last_error(), "CreateJobObject")
        info = _Extended()
        info.BasicLimitInformation.LimitFlags = _KILL_ON_JOB_CLOSE | _BREAKAWAY_OK
        if not k32.SetInformationJobObject(job, _EXTENDED_LIMITS, ctypes.byref(info), ctypes.sizeof(info)):
            raise OSError(ctypes.get_last_error(), "SetInformationJobObject")
        if not k32.AssignProcessToJobObject(job, k32.GetCurrentProcess()):
            raise OSError(ctypes.get_last_error(), "AssignProcessToJobObject")
        return job

    try:
        JOB = _tie_to_this_run()
    except OSError as e:  # the tests still run; only a cut-off run may leave programs open, as before
        print(f"tests: ผูกโปรแกรมที่เทสต์เปิดไว้กับรอบเทสต์ไม่ได้ ({e}) · ถ้ารอบเทสต์ถูกตัดกลางทาง ให้เช็กว่ามี run_api.py ค้างไหม",
              file=sys.stderr)
