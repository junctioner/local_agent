"""Fail-closed Windows path and pinned-parent primitives for WP02 publication.

This module is deliberately not a complete database publisher. It establishes
only the local-NTFS parent-handle boundary; DACL-protected staging and
FileRenameInfoEx publication are implemented by later layers.
"""
from __future__ import annotations

import ctypes
import ntpath
import os
import struct
import sys
from dataclasses import dataclass
from typing import Any


class WindowsPublisherUnsupportedError(RuntimeError):
    """The requested path/platform is outside the supported Windows profile."""


class WindowsPublisherPathError(RuntimeError):
    """A path or directory handle failed native validation."""


@dataclass(frozen=True, slots=True)
class WindowsFileIdentity:
    volume_serial_number: int
    file_id: bytes


class PinnedWindowsDirectory:
    """Owns a validated directory HANDLE and its stable file identity."""

    def __init__(self, handle: int, path: str, identity: WindowsFileIdentity) -> None:
        self._handle = handle
        self.path = path
        self.identity = identity

    @property
    def handle(self) -> int:
        if self._handle is None:
            raise WindowsPublisherPathError("directory handle is already closed")
        return self._handle

    def close(self) -> None:
        if self._handle is not None:
            _kernel32().CloseHandle(ctypes.c_void_p(self._handle))
            self._handle = None

    def __enter__(self) -> "PinnedWindowsDirectory":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()


def validate_local_ntfs_target_path(target_path: str | os.PathLike[str]) -> tuple[str, str]:
    """Return (absolute parent, basename) after lexical, fail-closed checks."""
    raw = os.fspath(target_path)
    if not isinstance(raw, str) or not raw or "\x00" in raw:
        raise WindowsPublisherPathError("target path must be a non-empty Unicode path")
    if not ntpath.isabs(raw):
        raise WindowsPublisherPathError("target path must be absolute")
    if raw.startswith(("\\\\", "\\\\?\\", "\\\\.\\")):
        raise WindowsPublisherUnsupportedError("UNC, device and extended-length paths are unsupported")
    if raw.endswith(("\\", "/")):
        raise WindowsPublisherPathError("target path must include a filename, not a directory")
    drive, tail = ntpath.splitdrive(raw)
    if len(drive) != 2 or drive[1] != ":" or not tail.startswith(("\\", "/")):
        raise WindowsPublisherUnsupportedError("only absolute drive-letter paths are supported")
    normalized = ntpath.normpath(raw)
    parent, basename = ntpath.split(normalized)
    if not basename or basename in (".", "..") or any(ch in basename for ch in "\\/:"):
        raise WindowsPublisherPathError("target must have a simple filename")
    if basename.endswith((" ", ".")):
        raise WindowsPublisherPathError("target filename has a Win32-ambiguous trailing character")
    if any(ord(character) < 32 or character in '<>"|?*' for character in basename):
        raise WindowsPublisherPathError("target filename contains a Win32-invalid character")
    # Win32 DOS device names remain reserved even when an extension is added.
    # Include the superscript digit aliases recognized by Windows.
    device_stem = basename.split(".", 1)[0].casefold()
    reserved_devices = {
        "con", "prn", "aux", "nul", "conin$", "conout$",
        *(f"com{digit}" for digit in "123456789¹²³"),
        *(f"lpt{digit}" for digit in "123456789¹²³"),
    }
    if device_stem in reserved_devices:
        raise WindowsPublisherPathError("target filename uses a reserved Win32 device name")
    if len(basename.encode("utf-16-le")) // 2 > 255:
        raise WindowsPublisherPathError("target filename exceeds the 255 UTF-16-unit component limit")
    # This implementation intentionally uses ordinary drive paths, not the
    # extended-length namespace. Refuse rather than rely on process manifest
    # or machine-wide long-path policy for >= MAX_PATH paths.
    if len(raw) >= 260:
        raise WindowsPublisherUnsupportedError("paths at or above MAX_PATH are not yet supported")
    return parent, basename


def _validate_local_ntfs_volume(kernel32: Any, root: str) -> None:
    """Require a fixed local drive backed by NTFS; isolated for deterministic tests."""
    if kernel32.GetDriveTypeW(root) != 3:  # DRIVE_FIXED
        raise WindowsPublisherUnsupportedError("only local fixed drives are supported")
    fs_name = ctypes.create_unicode_buffer(64)
    if not kernel32.GetVolumeInformationW(
        root, None, 0, None, None, None, fs_name, len(fs_name)
    ):
        raise _last_error("GetVolumeInformationW failed")
    if fs_name.value.upper() != "NTFS":
        raise WindowsPublisherUnsupportedError("only local NTFS is currently supported")


def open_pinned_local_ntfs_parent(
    target_path: str | os.PathLike[str],
) -> tuple[PinnedWindowsDirectory, str]:
    """Open every parent component without following reparse points.

    Returns the retained final-parent handle and the validated target basename.
    This does not yet establish a protected DACL or create a staging file.
    """
    if os.name != "nt" or sys.platform != "win32":
        raise WindowsPublisherUnsupportedError("Windows native publisher primitives require Windows")
    if struct.calcsize("P") != 8:
        raise WindowsPublisherUnsupportedError("only Windows x64 is supported")
    parent, basename = validate_local_ntfs_target_path(target_path)
    drive, _ = ntpath.splitdrive(parent)
    root = drive + "\\"
    kernel32 = _kernel32()
    _validate_local_ntfs_volume(kernel32, root)

    relative = ntpath.relpath(parent, root)
    components = [] if relative == "." else relative.split("\\")
    current = root
    retained: int | None = None
    try:
        for component in components:
            current = ntpath.join(current, component)
            handle = _open_directory_handle(kernel32, current)
            try:
                _assert_directory_not_reparse(kernel32, handle, current)
                identity = _query_file_identity(kernel32, handle)
            except BaseException:
                kernel32.CloseHandle(ctypes.c_void_p(handle))
                raise
            if retained is not None:
                kernel32.CloseHandle(ctypes.c_void_p(retained))
            retained = handle
        if retained is None:
            retained = _open_directory_handle(kernel32, root)
            _assert_directory_not_reparse(kernel32, retained, root)
            identity = _query_file_identity(kernel32, retained)
        return PinnedWindowsDirectory(retained, parent, identity), basename
    except BaseException:
        if retained is not None:
            kernel32.CloseHandle(ctypes.c_void_p(retained))
        raise


def _kernel32() -> Any:
    if os.name != "nt":
        raise WindowsPublisherUnsupportedError("Win32 APIs are unavailable on this platform")
    library = ctypes.WinDLL("kernel32", use_last_error=True)
    library.CreateFileW.argtypes = [
        ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p,
        ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p,
    ]
    library.CreateFileW.restype = ctypes.c_void_p
    library.GetDriveTypeW.argtypes = [ctypes.c_wchar_p]
    library.GetDriveTypeW.restype = ctypes.c_uint32
    library.GetVolumeInformationW.argtypes = [
        ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint32,
        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
        ctypes.c_wchar_p, ctypes.c_uint32,
    ]
    library.GetVolumeInformationW.restype = ctypes.c_int
    library.GetFileInformationByHandleEx.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32,
    ]
    library.GetFileInformationByHandleEx.restype = ctypes.c_int
    library.CloseHandle.argtypes = [ctypes.c_void_p]
    library.CloseHandle.restype = ctypes.c_int
    library.LocalFree.argtypes = [ctypes.c_void_p]
    library.LocalFree.restype = ctypes.c_void_p
    return library


def _last_error(message: str) -> WindowsPublisherPathError:
    return WindowsPublisherPathError(f"{message}: Win32 error {ctypes.get_last_error()}")


def _open_directory_handle(kernel32: Any, path: str) -> int:
    handle = kernel32.CreateFileW(
        path,
        0x00020000 | 0x00000080,  # READ_CONTROL | FILE_READ_ATTRIBUTES
        0x00000001 | 0x00000002 | 0x00000004,  # share read/write/delete
        None,
        3,  # OPEN_EXISTING
        0x02000000 | 0x00200000,  # BACKUP_SEMANTICS | OPEN_REPARSE_POINT
        None,
    )
    value = ctypes.cast(handle, ctypes.c_void_p).value if handle else None
    if value in (None, ctypes.c_void_p(-1).value):
        raise _last_error(f"CreateFileW failed for {path!r}")
    return int(value)


def _assert_directory_not_reparse(kernel32: Any, handle: int, path: str) -> None:
    class FILE_ATTRIBUTE_TAG_INFO(ctypes.Structure):
        _fields_ = [("FileAttributes", ctypes.c_uint32), ("ReparseTag", ctypes.c_uint32)]

    info = FILE_ATTRIBUTE_TAG_INFO()
    if not kernel32.GetFileInformationByHandleEx(
        ctypes.c_void_p(handle), 9, ctypes.byref(info), ctypes.sizeof(info)
    ):
        raise _last_error(f"FileAttributeTagInfo query failed for {path!r}")
    if info.FileAttributes & 0x00000400:
        raise WindowsPublisherPathError(f"reparse-point directory is forbidden: {path!r}")
    if not info.FileAttributes & 0x00000010:
        raise WindowsPublisherPathError(f"path component is not a directory: {path!r}")


def _query_file_identity(kernel32: Any, handle: int) -> WindowsFileIdentity:
    class FILE_ID_INFO(ctypes.Structure):
        _fields_ = [
            ("VolumeSerialNumber", ctypes.c_uint64),
            ("FileId", ctypes.c_ubyte * 16),
        ]

    info = FILE_ID_INFO()
    if not kernel32.GetFileInformationByHandleEx(
        ctypes.c_void_p(handle), 18, ctypes.byref(info), ctypes.sizeof(info)
    ):
        raise _last_error("FileIdInfo query failed")
    return WindowsFileIdentity(
        volume_serial_number=int(info.VolumeSerialNumber),
        file_id=bytes(info.FileId),
    )
