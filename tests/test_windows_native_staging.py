"""Windows integration tests for protected WP02 staging and publication."""
from __future__ import annotations

import ctypes
import os
import tempfile
import unittest
from pathlib import Path

from host.clea_host.infrastructure.windows_native_path_guard import (
    _query_file_identity,
    open_pinned_local_ntfs_parent,
)
from host.clea_host.infrastructure.windows_native_staging import (
    WindowsPublicationError,
    FILE_RENAME_INFO_EX,
    _open_parent_for_rename_root,
    WindowsStagingError,
    _advapi32,
    _current_user_sid,
    _kernel32,
    _verify_protected_dacl,
    create_protected_staging,
    publish_no_replace,
)


@unittest.skipUnless(os.name == "nt", "native DACL and HANDLE tests run only on Windows")
class WindowsNativeStagingTests(unittest.TestCase):
    def _open_parent(self, temp: str):
        target = Path(temp) / "target.sqlite3"
        parent, basename = open_pinned_local_ntfs_parent(target)
        return parent, basename, target

    def test_rejects_ambiguous_target_basename(self) -> None:
        with tempfile.TemporaryDirectory(dir=Path.home()) as temp:
            parent, _, _ = self._open_parent(temp)
            try:
                with self.assertRaises(WindowsStagingError):
                    create_protected_staging(parent, "..")
            finally:
                parent.close()

    def test_staging_dacl_identity_and_create_new(self) -> None:
        with tempfile.TemporaryDirectory(dir=Path.home()) as temp:
            parent, basename, _ = self._open_parent(temp)
            try:
                with create_protected_staging(parent, basename) as staging:
                    staging_path = Path(staging.database_path)
                    self.assertTrue(staging_path.is_file())
                    self.assertEqual(
                        staging.database_identity.volume_serial_number,
                        parent.identity.volume_serial_number,
                    )
                    self.assertEqual(len(staging.database_identity.file_id), 16)
                    self.assertTrue(staging.database_handle)
                    staging.revalidate()
                    sid = _current_user_sid(_advapi32(), _kernel32())
                    _verify_protected_dacl(_advapi32(), staging.database_handle, sid)

                    collision = _kernel32().CreateFileW(
                        str(staging_path), 0x80000000, 0x00000001 | 0x00000002,
                        None, 1, 0x00000080, None,
                    )
                    value = ctypes.cast(collision, ctypes.c_void_p).value if collision else None
                    self.assertIn(value, (None, ctypes.c_void_p(-1).value))
                    self.assertIn(ctypes.get_last_error(), (80, 183))
            finally:
                parent.close()


    def test_diagnostic_file_rename_info_ex_absolute_path(self) -> None:
        """Isolate the Win32 info class/ABI from RootDirectory-relative lookup."""
        with tempfile.TemporaryDirectory(dir=Path.home()) as temp:
            parent, basename, target = self._open_parent(temp)
            try:
                with create_protected_staging(parent, basename) as staging:
                    encoded = str(target).encode("utf-16-le")
                    size = ctypes.sizeof(FILE_RENAME_INFO_EX) + len(encoded)
                    buffer = ctypes.create_string_buffer(size)
                    info = ctypes.cast(
                        buffer, ctypes.POINTER(FILE_RENAME_INFO_EX)
                    ).contents
                    info.Flags = 0
                    info.RootDirectory = None
                    info.FileNameLength = len(encoded)
                    ctypes.memmove(
                        ctypes.addressof(buffer) + FILE_RENAME_INFO_EX.FileName.offset,
                        encoded,
                        len(encoded),
                    )
                    kernel32 = _kernel32()
                    kernel32.SetFileInformationByHandle.argtypes = [
                        ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32,
                    ]
                    kernel32.SetFileInformationByHandle.restype = ctypes.c_int
                    ok = kernel32.SetFileInformationByHandle(
                        ctypes.c_void_p(staging.database_handle),
                        22,
                        ctypes.cast(buffer, ctypes.c_void_p),
                        size,
                    )
                    self.assertTrue(
                        ok,
                        f"absolute-path FileRenameInfoEx diagnostic failed: {ctypes.get_last_error()}",
                    )
                    self.assertTrue(target.is_file())
            finally:
                parent.close()


    def test_diagnostic_legacy_file_rename_info_with_root_handle(self) -> None:
        """Compare legacy no-replace class against FileRenameInfoEx root-relative mode."""
        with tempfile.TemporaryDirectory(dir=Path.home()) as temp:
            parent, basename, target = self._open_parent(temp)
            try:
                with create_protected_staging(parent, basename) as staging:
                    encoded = basename.encode("utf-16-le")
                    size = ctypes.sizeof(FILE_RENAME_INFO_EX) + len(encoded)
                    buffer = ctypes.create_string_buffer(size)
                    info = ctypes.cast(
                        buffer, ctypes.POINTER(FILE_RENAME_INFO_EX)
                    ).contents
                    info.Flags = 0  # BOOLEAN ReplaceIfExists = FALSE for FileRenameInfo
                    root_handle = _open_parent_for_rename_root(parent, _kernel32())
                    info.RootDirectory = ctypes.c_void_p(root_handle)
                    info.FileNameLength = len(encoded)
                    ctypes.memmove(
                        ctypes.addressof(buffer) + FILE_RENAME_INFO_EX.FileName.offset,
                        encoded,
                        len(encoded),
                    )
                    try:
                        ok = _kernel32().SetFileInformationByHandle(
                            ctypes.c_void_p(staging.database_handle),
                            3,  # FileRenameInfo
                            ctypes.cast(buffer, ctypes.c_void_p),
                            size,
                        )
                        self.assertTrue(
                            ok,
                            f"legacy relative rename diagnostic failed: {ctypes.get_last_error()}",
                        )
                    finally:
                        _kernel32().CloseHandle(ctypes.c_void_p(root_handle))
                    self.assertTrue(target.is_file())
            finally:
                parent.close()


    def test_diagnostic_ntsetinformationfile_root_relative_ex(self) -> None:
        """Check native NT rename path when Win32 SetFileInformationByHandle rejects RootDirectory."""
        with tempfile.TemporaryDirectory(dir=Path.home()) as temp:
            parent, basename, target = self._open_parent(temp)
            try:
                with create_protected_staging(parent, basename) as staging:
                    encoded = basename.encode("utf-16-le")
                    size = ctypes.sizeof(FILE_RENAME_INFO_EX) + len(encoded)
                    buffer = ctypes.create_string_buffer(size)
                    info = ctypes.cast(
                        buffer, ctypes.POINTER(FILE_RENAME_INFO_EX)
                    ).contents
                    info.Flags = 0
                    root_handle = _open_parent_for_rename_root(parent, _kernel32())
                    info.RootDirectory = ctypes.c_void_p(root_handle)
                    info.FileNameLength = len(encoded)
                    ctypes.memmove(
                        ctypes.addressof(buffer) + FILE_RENAME_INFO_EX.FileName.offset,
                        encoded,
                        len(encoded),
                    )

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
                    iosb = IO_STATUS_BLOCK()
                    try:
                        status = ntdll.NtSetInformationFile(
                            ctypes.c_void_p(staging.database_handle),
                            ctypes.byref(iosb),
                            ctypes.cast(buffer, ctypes.c_void_p),
                            size,
                            65,  # FileRenameInformationEx
                        )
                        self.assertEqual(
                            status,
                            0,
                            f"NtSetInformationFile returned NTSTATUS 0x{status & 0xFFFFFFFF:08X}",
                        )
                    finally:
                        _kernel32().CloseHandle(ctypes.c_void_p(root_handle))
                    self.assertTrue(target.is_file())
            finally:
                parent.close()

    def test_file_rename_ex_no_replace_publishes_by_pinned_parent_handle(self) -> None:
        with tempfile.TemporaryDirectory(dir=Path.home()) as temp:
            parent, basename, target = self._open_parent(temp)
            try:
                with create_protected_staging(parent, basename) as staging:
                    staging_path = Path(staging.database_path)
                    published_path = publish_no_replace(staging, basename)
                    self.assertEqual(Path(published_path), target)
                    self.assertTrue(target.is_file())
                    self.assertFalse(staging_path.exists())
                    self.assertTrue(staging.published)
                    staging.revalidate()
                    self.assertEqual(
                        _query_file_identity(_kernel32(), staging.database_handle),
                        staging.database_identity,
                    )
            finally:
                parent.close()

    def test_file_rename_ex_no_replace_preserves_existing_target(self) -> None:
        with tempfile.TemporaryDirectory(dir=Path.home()) as temp:
            parent, basename, target = self._open_parent(temp)
            try:
                with create_protected_staging(parent, basename) as staging:
                    target.write_bytes(b"pre-existing target")
                    staging_path = Path(staging.database_path)
                    with self.assertRaises(WindowsPublicationError):
                        publish_no_replace(staging, basename)
                    self.assertEqual(target.read_bytes(), b"pre-existing target")
                    self.assertTrue(staging_path.is_file())
                    self.assertFalse(staging.published)
            finally:
                parent.close()


if __name__ == "__main__":
    unittest.main()
