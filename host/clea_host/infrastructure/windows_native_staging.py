"""Protected same-volume staging primitives for the Windows WP02 publisher.

The directory and database file receive a protected DACL containing exactly
two allow ACEs: FILE_ALL_ACCESS for SYSTEM and the current process user SID.
This protects against other principals, not hostile processes running as the
same user. The caller must keep the returned handles alive through publication.
"""
from __future__ import annotations

import ctypes
import ntpath
import os
import secrets
import struct
import sys
from dataclasses import dataclass
from typing import Any

from host.clea_host.infrastructure.windows_native_path_guard import (
    PinnedWindowsDirectory,
    WindowsFileIdentity,
    WindowsPublisherPathError,
    WindowsPublisherUnsupportedError,
    _kernel32,
    _query_file_identity,
    _assert_directory_not_reparse,
)


class WindowsStagingError(RuntimeError):
    """Protected staging creation or verification failed."""


@dataclass
class ProtectedStaging:
    directory: PinnedWindowsDirectory
    database_handle: int
    database_path: str
    database_identity: WindowsFileIdentity
    _kernel32: Any
    parent: PinnedWindowsDirectory
    user_sid: str
    published: bool = False

    def revalidate(self) -> None:
        """Revalidate pinned handles and all pathname identities before publication."""
        if ntpath.dirname(self.directory.path).casefold() != self.parent.path.casefold():
            raise WindowsStagingError("staging directory is not a direct child of target parent")
        verify_directory_chain_protection(self.parent, self.user_sid)
        _revalidate_directory_path(self.parent)
        if _query_file_identity(self._kernel32, self.directory.handle) != self.directory.identity:
            raise WindowsStagingError("pinned staging directory identity changed")
        _verify_protected_dacl(_advapi32(), self.directory.handle, self.user_sid)
        reopened_dir = _open_staging_directory(self._kernel32, self.directory.path)
        try:
            _assert_directory_not_reparse(self._kernel32, _handle_value(reopened_dir), self.directory.path)
            if _query_file_identity(self._kernel32, _handle_value(reopened_dir)) != self.directory.identity:
                raise WindowsStagingError("staging directory path resolves to a different object")
            _verify_protected_dacl(_advapi32(), reopened_dir, self.user_sid)
        finally:
            self._kernel32.CloseHandle(ctypes.c_void_p(_handle_value(reopened_dir)))

        if _query_file_identity(self._kernel32, self.database_handle) != self.database_identity:
            raise WindowsStagingError("pinned staging database identity changed")
        reopened_file = self._kernel32.CreateFileW(
            self.database_path, 0x00020000 | 0x00000080,
            0x00000001 | 0x00000002 | 0x00000004, None, 3,
            0x00200000, None,
        )
        file_value = _handle_value(reopened_file)
        if file_value is None:
            raise _last_error("unable to reopen staging database for identity verification")
        try:
            if _query_file_identity(self._kernel32, file_value) != self.database_identity:
                raise WindowsStagingError("staging database path resolves to a different object")
            _assert_regular_file(self._kernel32, file_value)
            _verify_protected_dacl(_advapi32(), file_value, self.user_sid)
        finally:
            self._kernel32.CloseHandle(ctypes.c_void_p(file_value))

    def open_for_publication(self) -> None:
        """Acquire DELETE access only after SQLite has closed every connection.

        The retained identity handle deliberately has no DELETE access. Some
        Windows SQLite VFS builds do not share DELETE access on their database
        handle, so holding such a handle during sqlite3.connect can prevent the
        database from opening. This second handle is acquired only in the
        post-finalization publication phase.
        """
        self.revalidate()
        handle = self._kernel32.CreateFileW(
            self.database_path,
            0x00010000 | 0x00020000 | 0x00000080,  # DELETE | READ_CONTROL | FILE_READ_ATTRIBUTES
            0x00000001 | 0x00000002 | 0x00000004,
            None,
            3,  # OPEN_EXISTING
            0x00200000,  # OPEN_REPARSE_POINT
            None,
        )
        value = _handle_value(handle)
        if value is None:
            raise _last_error("unable to acquire post-SQLite DELETE publication handle")
        try:
            if _query_file_identity(self._kernel32, value) != self.database_identity:
                raise WindowsStagingError("publication handle resolved to a different staging file")
            _assert_regular_file(self._kernel32, value)
            _verify_protected_dacl(_advapi32(), value, self.user_sid)
        except BaseException:
            self._kernel32.CloseHandle(ctypes.c_void_p(value))
            raise
        previous = self.database_handle
        self.database_handle = value
        if previous is not None:
            self._kernel32.CloseHandle(ctypes.c_void_p(previous))

    def close_database_handle(self) -> None:
        if self.database_handle is not None:
            self._kernel32.CloseHandle(ctypes.c_void_p(self.database_handle))
            self.database_handle = None

    def close(self) -> None:
        self.close_database_handle()
        self.directory.close()

    def __enter__(self) -> "ProtectedStaging":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()


def create_protected_staging(
    parent: PinnedWindowsDirectory,
    target_basename: str,
) -> ProtectedStaging:
    """Create a private child directory and exclusive empty database file.

    The staging directory is created below the already-pinned target parent,
    making it same-volume by construction. No target file is opened or changed.
    """
    if os.name != "nt" or sys.platform != "win32" or struct.calcsize("P") != 8:
        raise WindowsPublisherUnsupportedError("protected staging requires Windows x64")
    if (
        not target_basename
        or target_basename in (".", "..")
        or ntpath.basename(target_basename) != target_basename
        or target_basename.endswith((" ", "."))
        or any(ch in target_basename for ch in "\\\\/:")
    ):
        raise WindowsStagingError("target basename is not a simple filename")

    advapi32 = _advapi32()
    kernel32 = _kernel32()
    kernel32.CreateDirectoryW.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(SECURITY_ATTRIBUTES)]
    kernel32.CreateDirectoryW.restype = ctypes.c_int
    kernel32.GetCurrentProcess.argtypes = []
    kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    user_sid = _current_user_sid(advapi32, kernel32)
    _ensure_parent_rename_access(parent, kernel32)
    verify_directory_chain_protection(parent, user_sid)
    _revalidate_directory_path(parent)
    descriptor = _build_security_descriptor(advapi32, user_sid)
    security_attributes = SECURITY_ATTRIBUTES(
        ctypes.sizeof(SECURITY_ATTRIBUTES), descriptor, False
    )

    directory_path = ntpath.join(
        parent.path, ".clea-staging-" + secrets.token_hex(16)
    )
    if not kernel32.CreateDirectoryW(directory_path, ctypes.byref(security_attributes)):
        _free_local(advapi32, descriptor)
        raise _last_error("CreateDirectoryW failed for protected staging directory")

    directory_handle = None
    database_handle = None
    try:
        _revalidate_directory_path(parent)
        directory_handle = _open_staging_directory(kernel32, directory_path)
        _assert_directory_not_reparse(kernel32, _handle_value(directory_handle), directory_path)
        _verify_protected_dacl(advapi32, directory_handle, user_sid)
        directory_identity = _query_file_identity(kernel32, _handle_value(directory_handle))
        if directory_identity.volume_serial_number != parent.identity.volume_serial_number:
            raise WindowsStagingError("staging directory is not on the target parent volume")

        database_path = ntpath.join(directory_path, "database.sqlite3")
        database_handle = kernel32.CreateFileW(
            database_path,
            0xC0000000,  # GENERIC_READ | GENERIC_WRITE; DELETE is acquired after SQLite closes
            0x00000001 | 0x00000002 | 0x00000004,  # share read/write/delete for SQLite
            ctypes.byref(security_attributes),
            1,  # CREATE_NEW: never open or overwrite an existing file
            0x00000080,  # FILE_ATTRIBUTE_NORMAL
            None,
        )
        database_value = _handle_value(database_handle)
        if database_value is None:
            raise _last_error("CreateFileW(CREATE_NEW) failed for staging database")
        database_handle = ctypes.c_void_p(database_value)
        _verify_protected_dacl(advapi32, database_handle, user_sid)
        file_identity = _query_file_identity(kernel32, database_value)
        if file_identity.volume_serial_number != parent.identity.volume_serial_number:
            raise WindowsStagingError("staging database is not on the target parent volume")
        _assert_regular_file(kernel32, database_value)
        return ProtectedStaging(
            directory=PinnedWindowsDirectory(
                _handle_value(directory_handle), directory_path, directory_identity
            ),
            database_handle=database_value,
            database_path=database_path,
            database_identity=file_identity,
            _kernel32=kernel32,
            parent=parent,
            user_sid=user_sid,
        )
    except BaseException:
        if database_handle is not None:
            value = _handle_value(database_handle)
            if value is not None:
                kernel32.CloseHandle(ctypes.c_void_p(value))
        if directory_handle is not None:
            value = _handle_value(directory_handle)
            if value is not None:
                kernel32.CloseHandle(ctypes.c_void_p(value))
        # Do not recursively delete on an uncertain native failure. The
        # caller/operator can inspect the private staging path.
        raise
    finally:
        _free_local(advapi32, descriptor)


class SECURITY_ATTRIBUTES(ctypes.Structure):
    _fields_ = [
        ("nLength", ctypes.c_uint32),
        ("lpSecurityDescriptor", ctypes.c_void_p),
        ("bInheritHandle", ctypes.c_int),
    ]


class SID_AND_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("Sid", ctypes.c_void_p), ("Attributes", ctypes.c_uint32)]


def _advapi32() -> Any:
    if os.name != "nt":
        raise WindowsPublisherUnsupportedError("Win32 security APIs are unavailable")
    lib = ctypes.WinDLL("advapi32", use_last_error=True)
    lib.OpenProcessToken.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)]
    lib.OpenProcessToken.restype = ctypes.c_int
    lib.GetTokenInformation.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32,
        ctypes.POINTER(ctypes.c_uint32),
    ]
    lib.GetTokenInformation.restype = ctypes.c_int
    lib.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_wchar_p)]
    lib.ConvertSidToStringSidW.restype = ctypes.c_int
    lib.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [
        ctypes.c_wchar_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(ctypes.c_uint32),
    ]
    lib.ConvertStringSecurityDescriptorToSecurityDescriptorW.restype = ctypes.c_int
    lib.GetSecurityInfo.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_uint32,
        ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(ctypes.c_void_p),
    ]
    lib.GetSecurityInfo.restype = ctypes.c_uint32
    lib.GetSecurityDescriptorControl.argtypes = [
        ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint16), ctypes.POINTER(ctypes.c_uint32),
    ]
    lib.GetSecurityDescriptorControl.restype = ctypes.c_int
    lib.GetSecurityDescriptorDacl.argtypes = [
        ctypes.c_void_p, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(ctypes.c_int),
    ]
    lib.GetSecurityDescriptorDacl.restype = ctypes.c_int
    lib.GetAclInformation.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int]
    lib.GetAclInformation.restype = ctypes.c_int
    lib.GetAce.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)]
    lib.GetAce.restype = ctypes.c_int
    return lib


def _current_user_sid(advapi32: Any, kernel32: Any) -> str:
    process = kernel32.GetCurrentProcess()
    token = ctypes.c_void_p()
    if not advapi32.OpenProcessToken(process, 0x0008, ctypes.byref(token)):
        raise _last_error("OpenProcessToken failed")
    try:
        needed = ctypes.c_uint32()
        advapi32.GetTokenInformation(token, 1, None, 0, ctypes.byref(needed))
        if not needed.value:
            raise _last_error("GetTokenInformation(TokenUser) size query failed")
        buffer = ctypes.create_string_buffer(needed.value)
        if not advapi32.GetTokenInformation(
            token, 1, buffer, needed.value, ctypes.byref(needed)
        ):
            raise _last_error("GetTokenInformation(TokenUser) failed")
        token_user = ctypes.cast(buffer, ctypes.POINTER(SID_AND_ATTRIBUTES)).contents
        sid_text = ctypes.c_wchar_p()
        if not advapi32.ConvertSidToStringSidW(token_user.Sid, ctypes.byref(sid_text)):
            raise _last_error("ConvertSidToStringSidW failed")
        try:
            return sid_text.value
        finally:
            kernel32.LocalFree(ctypes.cast(sid_text, ctypes.c_void_p))
    finally:
        kernel32.CloseHandle(token)


def _build_security_descriptor(advapi32: Any, user_sid: str) -> ctypes.c_void_p:
    # D:P marks the DACL protected (no inherited ACEs). FA is FILE_ALL_ACCESS.
    sddl = f"D:P(A;;FA;;;SY)(A;;FA;;;{user_sid})"
    descriptor = ctypes.c_void_p()
    if not advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW(
        sddl, 1, ctypes.byref(descriptor), None
    ):
        raise _last_error("failed to build protected staging security descriptor")
    return descriptor


def _verify_protected_dacl(advapi32: Any, handle: Any, user_sid: str) -> None:
    owner = ctypes.c_void_p()
    group = ctypes.c_void_p()
    dacl = ctypes.c_void_p()
    descriptor = ctypes.c_void_p()
    status = advapi32.GetSecurityInfo(
        handle, 1, 0x00000004,  # SE_FILE_OBJECT, DACL_SECURITY_INFORMATION
        ctypes.byref(owner), ctypes.byref(group), ctypes.byref(dacl),
        None, ctypes.byref(descriptor),
    )
    if status != 0:
        raise WindowsStagingError(f"GetSecurityInfo failed: Win32 error {status}")
    try:
        control = ctypes.c_uint16()
        revision = ctypes.c_uint32()
        if not advapi32.GetSecurityDescriptorControl(
            descriptor, ctypes.byref(control), ctypes.byref(revision)
        ):
            raise _last_error("GetSecurityDescriptorControl failed")
        if not control.value & 0x1000:  # SE_DACL_PROTECTED
            raise WindowsStagingError("staging DACL is not protected from inheritance")
        present = ctypes.c_int()
        defaulted = ctypes.c_int()
        actual_dacl = ctypes.c_void_p()
        if not advapi32.GetSecurityDescriptorDacl(
            descriptor, ctypes.byref(present), ctypes.byref(actual_dacl),
            ctypes.byref(defaulted),
        ) or not present.value or not actual_dacl.value:
            raise WindowsStagingError("staging object has no explicit DACL")
        acl_info = ACL_SIZE_INFORMATION()
        if not advapi32.GetAclInformation(
            actual_dacl, ctypes.byref(acl_info), ctypes.sizeof(acl_info), 2
        ):
            raise _last_error("GetAclInformation failed")
        if acl_info.AceCount != 2:
            raise WindowsStagingError("staging DACL must contain exactly two ACEs")
        found = set()
        for index in range(acl_info.AceCount):
            ace_pointer = ctypes.c_void_p()
            if not advapi32.GetAce(actual_dacl, index, ctypes.byref(ace_pointer)):
                raise _last_error("GetAce failed")
            ace = ctypes.cast(ace_pointer, ctypes.POINTER(ACCESS_ALLOWED_ACE)).contents
            if ace.Header.AceType != 0 or ace.Header.AceFlags != 0:
                raise WindowsStagingError("staging DACL contains a non-allow or inherited ACE")
            if ace.Mask != 0x001F01FF:  # FILE_ALL_ACCESS
                raise WindowsStagingError("staging DACL ACE has an unexpected access mask")
            sid_pointer = ctypes.c_void_p(
                ace_pointer.value + ACCESS_ALLOWED_ACE.SidStart.offset
            )
            sid_text = ctypes.c_wchar_p()
            if not advapi32.ConvertSidToStringSidW(sid_pointer, ctypes.byref(sid_text)):
                raise _last_error("ConvertSidToStringSidW(ACE) failed")
            try:
                found.add(sid_text.value)
            finally:
                _kernel32().LocalFree(ctypes.cast(sid_text, ctypes.c_void_p))
        if found != {"S-1-5-18", user_sid}:
            raise WindowsStagingError("staging DACL principals differ from SYSTEM and current user")
    finally:
        if descriptor.value:
            _kernel32().LocalFree(descriptor)


class ACE_HEADER(ctypes.Structure):
    _fields_ = [("AceType", ctypes.c_ubyte), ("AceFlags", ctypes.c_ubyte), ("AceSize", ctypes.c_uint16)]


class ACCESS_ALLOWED_ACE(ctypes.Structure):
    _fields_ = [
        ("Header", ACE_HEADER),
        ("Mask", ctypes.c_uint32),
        ("SidStart", ctypes.c_uint32),
    ]


class ACL_SIZE_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("AceCount", ctypes.c_uint32),
        ("AclBytesInUse", ctypes.c_uint32),
        ("AclBytesFree", ctypes.c_uint32),
    ]


def _open_staging_directory(kernel32: Any, path: str) -> ctypes.c_void_p:
    handle = kernel32.CreateFileW(
        path, 0x00020000 | 0x00000080,  # READ_CONTROL | FILE_READ_ATTRIBUTES
        0x00000001 | 0x00000002 | 0x00000004, None, 3,
        0x02000000 | 0x00200000, None,  # BACKUP_SEMANTICS | OPEN_REPARSE_POINT
    )
    value = _handle_value(handle)
    if value is None:
        raise _last_error("unable to reopen staging directory without following reparse points")
    return ctypes.c_void_p(value)


def _assert_regular_file(kernel32: Any, handle: int) -> None:
    class FILE_ATTRIBUTE_TAG_INFO(ctypes.Structure):
        _fields_ = [("FileAttributes", ctypes.c_uint32), ("ReparseTag", ctypes.c_uint32)]
    info = FILE_ATTRIBUTE_TAG_INFO()
    if not kernel32.GetFileInformationByHandleEx(
        ctypes.c_void_p(handle), 9, ctypes.byref(info), ctypes.sizeof(info)
    ):
        raise _last_error("FileAttributeTagInfo query failed for staging database")
    if info.FileAttributes & (0x00000400 | 0x00000010):
        raise WindowsStagingError("staging database is a reparse point or directory")


def _handle_value(handle: Any) -> int | None:
    if not handle:
        return None
    value = ctypes.cast(handle, ctypes.c_void_p).value
    if value in (None, ctypes.c_void_p(-1).value):
        return None
    return int(value)


def _free_local(advapi32: Any, pointer: Any) -> None:
    if pointer:
        _kernel32().LocalFree(pointer)


def _last_error(message: str) -> WindowsStagingError:
    return WindowsStagingError(f"{message}: Win32 error {ctypes.get_last_error()}")


def verify_parent_directory_protection(
    parent: PinnedWindowsDirectory, user_sid: str
) -> None:
    """Reject parent DACLs that let another principal replace staging entries.

    This is deliberately conservative: any non-user/non-SYSTEM allow ACE that
    grants deletion, ACL/owner changes, or generic write is rejected, even if
    a later deny ACE might narrow the effective rights.
    """
    advapi32 = _advapi32()
    owner = ctypes.c_void_p()
    group = ctypes.c_void_p()
    dacl = ctypes.c_void_p()
    descriptor = ctypes.c_void_p()
    status = advapi32.GetSecurityInfo(
        ctypes.c_void_p(parent.handle), 1,
        0x00000001 | 0x00000004,  # OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION
        ctypes.byref(owner), ctypes.byref(group), ctypes.byref(dacl),
        None, ctypes.byref(descriptor),
    )
    if status != 0:
        raise WindowsStagingError(f"GetSecurityInfo(parent) failed: Win32 error {status}")
    try:
        owner_sid = _sid_to_string(advapi32, owner)
        if owner_sid not in (user_sid, "S-1-5-18", "S-1-5-32-544", "S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464"):
            raise WindowsStagingError("target parent owner is neither current user nor SYSTEM")
        control = ctypes.c_uint16()
        revision = ctypes.c_uint32()
        if not advapi32.GetSecurityDescriptorControl(
            descriptor, ctypes.byref(control), ctypes.byref(revision)
        ):
            raise _last_error("GetSecurityDescriptorControl(parent) failed")
        present = ctypes.c_int()
        defaulted = ctypes.c_int()
        actual_dacl = ctypes.c_void_p()
        if not advapi32.GetSecurityDescriptorDacl(
            descriptor, ctypes.byref(present), ctypes.byref(actual_dacl),
            ctypes.byref(defaulted),
        ) or not present.value or not actual_dacl.value:
            raise WindowsStagingError("target parent has no explicit DACL")
        acl_info = ACL_SIZE_INFORMATION()
        if not advapi32.GetAclInformation(
            actual_dacl, ctypes.byref(acl_info), ctypes.sizeof(acl_info), 2
        ):
            raise _last_error("GetAclInformation(parent) failed")
        dangerous = 0x00010000 | 0x00000040 | 0x00040000 | 0x00080000 | 0x40000000 | 0x10000000
        for index in range(acl_info.AceCount):
            ace_pointer = ctypes.c_void_p()
            if not advapi32.GetAce(actual_dacl, index, ctypes.byref(ace_pointer)):
                raise _last_error("GetAce(parent) failed")
            header = ctypes.cast(ace_pointer, ctypes.POINTER(ACE_HEADER)).contents
            if header.AceType not in (0, 1):  # ACCESS_ALLOWED_ACE / ACCESS_DENIED_ACE
                raise WindowsStagingError("target parent DACL contains unsupported ACE type")
            if header.AceType == 1 or header.AceFlags & 0x08:  # deny or inherit-only ACE
                continue
            ace = ctypes.cast(ace_pointer, ctypes.POINTER(ACCESS_ALLOWED_ACE)).contents
            sid_pointer = ctypes.c_void_p(
                ace_pointer.value + ACCESS_ALLOWED_ACE.SidStart.offset
            )
            principal = _sid_to_string(advapi32, sid_pointer)
            if principal in (user_sid, "S-1-5-18", "S-1-5-32-544", "S-1-3-4", "S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464"):
                continue
            if ace.Mask & dangerous:
                raise WindowsStagingError(
                    f"directory {parent.path!r} grants untrusted SID {principal} mask 0x{ace.Mask:08X} flags 0x{header.AceFlags:02X}"
                )
    finally:
        if descriptor.value:
            _kernel32().LocalFree(descriptor)


def _sid_to_string(advapi32: Any, sid: Any) -> str:
    sid_text = ctypes.c_wchar_p()
    if not advapi32.ConvertSidToStringSidW(sid, ctypes.byref(sid_text)):
        raise _last_error("ConvertSidToStringSidW failed while inspecting ACL")
    try:
        return sid_text.value
    finally:
        _kernel32().LocalFree(ctypes.cast(sid_text, ctypes.c_void_p))


def verify_directory_chain_protection(
    parent: PinnedWindowsDirectory, user_sid: str
) -> None:
    """Check every directory from target parent through the drive root."""
    from host.clea_host.infrastructure.windows_native_path_guard import (
        open_pinned_local_ntfs_parent,
    )
    current = parent.path
    while True:
        probe = ntpath.join(current, ".clea-acl-probe")
        opened, _ = open_pinned_local_ntfs_parent(probe)
        try:
            if current.casefold() == parent.path.casefold() and opened.identity != parent.identity:
                raise WindowsStagingError("target parent path resolves to a different directory")
            verify_parent_directory_protection(opened, user_sid)
        finally:
            opened.close()
        drive, tail = ntpath.splitdrive(current)
        if not tail.strip("\\/"):
            break
        current = ntpath.dirname(current.rstrip("\\/"))
        if not current:
            current = drive + "\\"

def _revalidate_directory_path(parent: PinnedWindowsDirectory) -> None:
    """Resolve the retained parent path again and require the same file ID."""
    from host.clea_host.infrastructure.windows_native_path_guard import (
        open_pinned_local_ntfs_parent,
    )
    probe = ntpath.join(parent.path, ".clea-parent-identity-probe")
    reopened, _ = open_pinned_local_ntfs_parent(probe)
    try:
        if reopened.identity != parent.identity:
            raise WindowsStagingError("target parent path now resolves to a different directory")
    finally:
        reopened.close()


class WindowsPublicationError(WindowsStagingError):
    """No-replace publication failed without claiming target publication."""


class WindowsPublicationVerificationError(WindowsStagingError):
    """Rename succeeded but the destination identity could not be verified."""


class FILE_RENAME_INFO_EX(ctypes.Structure):
    _fields_ = [
        ("Flags", ctypes.c_uint32),
        ("RootDirectory", ctypes.c_void_p),
        ("FileNameLength", ctypes.c_uint32),
        ("FileName", ctypes.c_wchar * 1),
    ]


def _ensure_parent_rename_access(
    parent: PinnedWindowsDirectory, kernel32: Any
) -> None:
    """Reopen the pinned parent with the directory right needed for rename."""
    handle = kernel32.CreateFileW(
        parent.path,
        0x00020000 | 0x00000080 | 0x00000020,  # READ_CONTROL | READ_ATTRIBUTES | FILE_TRAVERSE
        0x00000001 | 0x00000002 | 0x00000004,
        None,
        3,  # OPEN_EXISTING
        0x02000000 | 0x00200000,  # BACKUP_SEMANTICS | OPEN_REPARSE_POINT
        None,
    )
    value = _handle_value(handle)
    if value is None:
        raise _last_error("unable to open target parent with FILE_TRAVERSE")
    try:
        _assert_directory_not_reparse(kernel32, value, parent.path)
        identity = _query_file_identity(kernel32, value)
        if identity != parent.identity:
            raise WindowsStagingError("target parent changed while acquiring publication access")
    except BaseException:
        kernel32.CloseHandle(ctypes.c_void_p(value))
        raise
    old_handle = parent.handle
    parent._handle = value
    kernel32.CloseHandle(ctypes.c_void_p(old_handle))



def _open_parent_for_rename_root(
    parent: PinnedWindowsDirectory, kernel32: Any
) -> int:
    """Open RootDirectory with the narrow traverse/read-attributes access mask."""
    handle = kernel32.CreateFileW(
        parent.path,
        0x00000001 | 0x00000020 | 0x00000080,  # FILE_LIST_DIRECTORY | FILE_TRAVERSE | FILE_READ_ATTRIBUTES
        0x00000001 | 0x00000002 | 0x00000004,
        None,
        3,
        0x02000000 | 0x00200000,
        None,
    )
    value = _handle_value(handle)
    if value is None:
        raise _last_error("unable to open RootDirectory with traverse/read-attributes")
    try:
        _assert_directory_not_reparse(kernel32, value, parent.path)
        if _query_file_identity(kernel32, value) != parent.identity:
            raise WindowsStagingError("RootDirectory path resolves to a different parent")
        return value
    except BaseException:
        kernel32.CloseHandle(ctypes.c_void_p(value))
        raise


def publish_no_replace(
    staging: ProtectedStaging, target_basename: str
) -> str:
    """Move the retained staging file into the pinned parent without replacement.

    Uses NtSetInformationFile(FileRenameInformationEx) with Flags=0 and a
    pinned parent RootDirectory HANDLE. No path-based rename, overwrite, or copy fallback exists.
    """
    if staging.published:
        raise WindowsPublicationError("staging database has already been published")
    if (
        not target_basename
        or target_basename in (".", "..")
        or ntpath.basename(target_basename) != target_basename
        or any(ch in target_basename for ch in "\\\\/:")
    ):
        raise WindowsPublicationError("target basename is not a simple filename")
    if ctypes.sizeof(ctypes.c_void_p) != 8 or ctypes.sizeof(ctypes.c_wchar) != 2:
        raise WindowsPublisherUnsupportedError("FileRenameInfoEx requires Windows x64 UTF-16 ABI")
    if (
        FILE_RENAME_INFO_EX.RootDirectory.offset != 8
        or FILE_RENAME_INFO_EX.FileNameLength.offset != 16
        or FILE_RENAME_INFO_EX.FileName.offset != 20
    ):
        raise WindowsPublisherUnsupportedError("unexpected FILE_RENAME_INFO_EX x64 ABI layout")

    staging.revalidate()
    staging.open_for_publication()
    kernel32 = staging._kernel32
    class IO_STATUS_BLOCK(ctypes.Structure):
        _fields_ = [
            ("Status", ctypes.c_void_p),
            ("Information", ctypes.c_size_t),
        ]

    ntdll = ctypes.WinDLL("ntdll", use_last_error=True)
    ntdll.NtSetInformationFile.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(IO_STATUS_BLOCK),
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_int,
    ]
    ntdll.NtSetInformationFile.restype = ctypes.c_long

    encoded_name = target_basename.encode("utf-16-le")
    buffer_size = ctypes.sizeof(FILE_RENAME_INFO_EX) + len(encoded_name)
    buffer = ctypes.create_string_buffer(buffer_size)
    info = ctypes.cast(buffer, ctypes.POINTER(FILE_RENAME_INFO_EX)).contents
    info.Flags = 0  # no FILE_RENAME_REPLACE_IF_EXISTS
    root_handle = _open_parent_for_rename_root(staging.parent, kernel32)
    info.RootDirectory = ctypes.c_void_p(root_handle)
    info.FileNameLength = len(encoded_name)
    ctypes.memmove(
        ctypes.addressof(buffer) + FILE_RENAME_INFO_EX.FileName.offset,
        encoded_name,
        len(encoded_name),
    )
    iosb = IO_STATUS_BLOCK()
    try:
        ntstatus = ntdll.NtSetInformationFile(
            ctypes.c_void_p(staging.database_handle),
            ctypes.byref(iosb),
            ctypes.cast(buffer, ctypes.c_void_p),
            buffer_size,
            65,  # FileRenameInformationEx (NT FILE_INFORMATION_CLASS)
        )
    finally:
        kernel32.CloseHandle(ctypes.c_void_p(root_handle))
    if ntstatus < 0:
        raise WindowsPublicationError(
            f"NtSetInformationFile FileRenameInformationEx failed: NTSTATUS 0x{ntstatus & 0xFFFFFFFF:08X}"
        )

    target_path = ntpath.join(staging.parent.path, target_basename)
    staging.database_path = target_path
    staging.published = True

    target_handle = kernel32.CreateFileW(
        target_path,
        0x00020000 | 0x00000080,  # READ_CONTROL | FILE_READ_ATTRIBUTES
        0x00000001 | 0x00000002 | 0x00000004,
        None,
        3,  # OPEN_EXISTING
        0x00200000,  # OPEN_REPARSE_POINT
        None,
    )
    target_value = _handle_value(target_handle)
    if target_value is None:
        raise WindowsPublicationVerificationError(
            "rename returned success but destination could not be reopened"
        )
    try:
        if _query_file_identity(kernel32, target_value) != staging.database_identity:
            raise WindowsPublicationVerificationError(
                "rename returned success but destination file identity differs from staging"
            )
        _assert_regular_file(kernel32, target_value)
        _verify_protected_dacl(_advapi32(), target_value, staging.user_sid)
        _revalidate_directory_path(staging.parent)
    except WindowsPublicationVerificationError:
        raise
    except BaseException as exc:
        raise WindowsPublicationVerificationError(
            f"rename succeeded but destination verification failed: {exc}"
        ) from exc
    finally:
        kernel32.CloseHandle(ctypes.c_void_p(target_value))
    return target_path
