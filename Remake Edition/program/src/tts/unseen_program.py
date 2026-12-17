"""Runs a small helper program where none of its windows can show: on a Windows desktop of its own that is never displayed.
Hiding its console is not enough, as a program that crashes opens an error window of its own."""
import ctypes
import subprocess
from ctypes import wintypes
from pathlib import Path

DESKTOP_NAME = "MantellaHelpers"
GENERIC_ALL = 0x10000000
WAIT_OBJECT_0 = 0
WAIT_TIMEOUT = 0x102


class StartupInfo(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("lpReserved", wintypes.LPWSTR), ("lpDesktop", wintypes.LPWSTR), ("lpTitle", wintypes.LPWSTR),
                ("dwX", wintypes.DWORD), ("dwY", wintypes.DWORD), ("dwXSize", wintypes.DWORD), ("dwYSize", wintypes.DWORD),
                ("dwXCountChars", wintypes.DWORD), ("dwYCountChars", wintypes.DWORD), ("dwFillAttribute", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("wShowWindow", wintypes.WORD), ("cbReserved2", wintypes.WORD), ("lpReserved2", ctypes.c_void_p),
                ("hStdInput", wintypes.HANDLE), ("hStdOutput", wintypes.HANDLE), ("hStdError", wintypes.HANDLE)]


class ProcessInformation(ctypes.Structure):
    _fields_ = [("hProcess", wintypes.HANDLE), ("hThread", wintypes.HANDLE), ("dwProcessId", wintypes.DWORD), ("dwThreadId", wintypes.DWORD)]


_user32 = ctypes.WinDLL("user32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_user32.CreateDesktopW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
_user32.CreateDesktopW.restype = wintypes.HANDLE
_kernel32.CreateProcessW.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, wintypes.BOOL, wintypes.DWORD,
                                     ctypes.c_void_p, wintypes.LPCWSTR, ctypes.POINTER(StartupInfo), ctypes.POINTER(ProcessInformation)]
_kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
_kernel32.WaitForSingleObject.restype = wintypes.DWORD
_kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
_kernel32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
_kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

_desktop = None # Kept open while Mantella runs: Windows removes a desktop nobody holds


def _open_desktop() -> None:
    global _desktop
    if _desktop is None:
        _desktop = _user32.CreateDesktopW(DESKTOP_NAME, None, None, 0, GENERIC_ALL, None)
    if not _desktop:
        _desktop = None
        raise ctypes.WinError(ctypes.get_last_error())


def run_unseen(command: list[str], folder: str | Path, seconds: float) -> int:
    """Runs command in folder and returns its exit code.
    Raises subprocess.TimeoutExpired when it had to be stopped after seconds, and OSError when it could not be started unseen
    (it is then not started at all)."""
    _open_desktop()
    startup = StartupInfo(cb=ctypes.sizeof(StartupInfo), lpDesktop=DESKTOP_NAME)
    process = ProcessInformation()
    line = ctypes.create_unicode_buffer(subprocess.list2cmdline(command)) # Windows may write into it
    if not _kernel32.CreateProcessW(None, line, None, None, False, subprocess.CREATE_NO_WINDOW, None, str(folder),
                                    ctypes.byref(startup), ctypes.byref(process)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        waited = _kernel32.WaitForSingleObject(process.hProcess, int(seconds * 1000))
        if waited == WAIT_TIMEOUT:
            _kernel32.TerminateProcess(process.hProcess, 1)
            _kernel32.WaitForSingleObject(process.hProcess, 2000) # Until it let go of its files
            raise subprocess.TimeoutExpired(command, seconds)
        if waited != WAIT_OBJECT_0:
            raise ctypes.WinError(ctypes.get_last_error())
        code = wintypes.DWORD()
        if not _kernel32.GetExitCodeProcess(process.hProcess, ctypes.byref(code)):
            raise ctypes.WinError(ctypes.get_last_error())
        return code.value
    finally:
        _kernel32.CloseHandle(process.hThread)
        _kernel32.CloseHandle(process.hProcess)
