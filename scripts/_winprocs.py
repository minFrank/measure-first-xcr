#!/usr/bin/env python
# _winprocs.py - dump python process command lines (read-only inspection, no kill)
import ctypes, ctypes.wintypes as w

nt = ctypes.WinDLL("ntdll")
k32 = ctypes.WinDLL("kernel32")

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
ProcessCommandLineInformation = 60

def cmdline(pid):
    h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return None
    try:
        n = w.DWORD(0)
        nt.NtQueryInformationProcess(h, ProcessCommandLineInformation, None, 0, ctypes.byref(n))
        buf = ctypes.create_string_buffer(n.value or 2048)
        st = nt.NtQueryInformationProcess(h, ProcessCommandLineInformation, buf, n, ctypes.byref(n))
        if st != 0:
            return None
        # returned as UNICODE_STRING: USHORT Length, USHORT Max, ptr (packed in buf)
        length = int.from_bytes(buf.raw[0:2], "little")
        return buf.raw[24:24 + length].decode("utf-16-le", "replace")
    finally:
        k32.CloseHandle(h)

arr = (w.DWORD * 4096)()
got = w.DWORD(0)
ps = ctypes.WinDLL("psapi")
ps.EnumProcesses(ctypes.byref(arr), ctypes.sizeof(arr), ctypes.byref(got))
for i in range(got.value // 4):
    pid = arr[i]
    cl = cmdline(pid)
    if cl and ("python" in cl.lower() or "ep15" in cl.lower() or "run_ep15" in cl.lower()):
        print(pid, "|", cl[:220].replace("\n", " "))
