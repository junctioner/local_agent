"""Windows integration tests for protected WP02 staging and publication."""
from __future__ import annotations

import ctypes
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from host.clea_host.infrastructure.windows_native_path_guard import (
    WindowsFileIdentity,
    WindowsPublisherPathError,
    _query_file_identity,
    open_pinned_local_ntfs_parent,
)
from host.clea_host.infrastructure.windows_native_staging import (
    WindowsPublicationError,
    WindowsStagingError,
    _advapi32,
    _current_user_sid,
    _kernel32,
    _open_staging_directory,
    _verify_protected_dacl,
    verify_parent_directory_protection,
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

    def test_revalidation_rejects_replaced_staging_file_identity(self) -> None:
        with tempfile.TemporaryDirectory(dir=Path.home()) as temp:
            parent, basename, _ = self._open_parent(temp)
            try:
                with create_protected_staging(parent, basename) as staging:
                    original = Path(staging.database_path)
                    moved = original.with_name("database.original")
                    os.rename(original, moved)
                    original.write_bytes(b"replacement object")
                    with self.assertRaises(WindowsStagingError):
                        staging.revalidate()
                    self.assertTrue(moved.is_file())
                    self.assertEqual(original.read_bytes(), b"replacement object")
            finally:
                parent.close()

    def test_revalidation_rejects_staging_file_reparse_point_substitution(self) -> None:
        with tempfile.TemporaryDirectory(dir=Path.home()) as temp:
            parent, basename, _ = self._open_parent(temp)
            outside = Path(temp) / "outside.sqlite3"
            outside.write_bytes(b"outside object")
            try:
                with create_protected_staging(parent, basename) as staging:
                    original = Path(staging.database_path)
                    moved = original.with_name("database.original")
                    os.rename(original, moved)
                    try:
                        os.symlink(outside, original)
                    except OSError as exc:
                        self.skipTest(f"file symlink creation is unavailable: {exc}")
                    with self.assertRaises(WindowsStagingError):
                        staging.revalidate()
                    self.assertEqual(outside.read_bytes(), b"outside object")
            finally:
                parent.close()
    def test_revalidation_rejects_staging_directory_path_identity_mismatch(self) -> None:
        with tempfile.TemporaryDirectory(dir=Path.home()) as temp:
            parent, basename, _ = self._open_parent(temp)
            try:
                with create_protected_staging(parent, basename) as first:
                    with create_protected_staging(parent, basename) as second:
                        # Model path re-resolution returning a different
                        # directory object while the original HANDLE remains valid.
                        with patch(
                            "host.clea_host.infrastructure.windows_native_staging._open_staging_directory",
                            side_effect=lambda kernel32, _path: _open_staging_directory(
                                kernel32, second.directory.path
                            ),
                        ):
                            with self.assertRaises(WindowsStagingError):
                                first.revalidate()
            finally:
                parent.close()
    def test_rejects_parent_symlink_component(self) -> None:
        with tempfile.TemporaryDirectory(dir=Path.home()) as temp:
            root = Path(temp)
            real_parent = root / "real"
            real_parent.mkdir()
            link_parent = root / "linked"
            try:
                os.symlink(real_parent, link_parent, target_is_directory=True)
            except OSError as exc:
                self.skipTest(f"directory symlink creation is unavailable: {exc}")
            with self.assertRaises(WindowsPublisherPathError):
                open_pinned_local_ntfs_parent(link_parent / "fresh.sqlite3")

    def test_rejects_junction_parent_component(self) -> None:
        with tempfile.TemporaryDirectory(dir=Path.home()) as temp:
            root = Path(temp)
            real_parent = root / "real"
            real_parent.mkdir()
            junction_parent = root / "junction"
            result = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(junction_parent), str(real_parent)],
                capture_output=True, text=True, check=False,
            )
            if result.returncode != 0:
                self.skipTest(f"junction creation is unavailable: {result.stderr or result.stdout}")
            with self.assertRaises(WindowsPublisherPathError):
                open_pinned_local_ntfs_parent(junction_parent / "fresh.sqlite3")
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

    def test_staging_volume_identity_mismatch_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory(dir=Path.home()) as temp:
            parent, basename, _ = self._open_parent(temp)
            original_query = _query_file_identity

            def report_wrong_volume(kernel32, handle):
                identity = original_query(kernel32, handle)
                if identity != parent.identity:
                    return WindowsFileIdentity(identity.volume_serial_number + 1, identity.file_id)
                return identity

            try:
                with patch(
                    "host.clea_host.infrastructure.windows_native_staging._query_file_identity",
                    side_effect=report_wrong_volume,
                ):
                    with self.assertRaises(WindowsStagingError):
                        create_protected_staging(parent, basename)
            finally:
                parent.close()
    def test_parent_acl_with_untrusted_delete_child_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory(dir=Path.home()) as temp:
            parent, _, _ = self._open_parent(temp)
            descriptor = ctypes.c_void_p()
            try:
                sid = _current_user_sid(_advapi32(), _kernel32())
                sddl = f"D:(A;;FA;;;{sid})(A;;0x40;;;WD)"
                if not _advapi32().ConvertStringSecurityDescriptorToSecurityDescriptorW(
                    sddl, 1, ctypes.byref(descriptor), None
                ):
                    self.fail(f"could not build test DACL: {ctypes.get_last_error()}")
                present = ctypes.c_int()
                defaulted = ctypes.c_int()
                dacl = ctypes.c_void_p()
                if not _advapi32().GetSecurityDescriptorDacl(
                    descriptor, ctypes.byref(present), ctypes.byref(dacl),
                    ctypes.byref(defaulted),
                ) or not present.value:
                    self.fail("test DACL did not contain an explicit DACL")
                set_security_info = _advapi32().SetSecurityInfo
                set_security_info.argtypes = [
                    ctypes.c_void_p, ctypes.c_int, ctypes.c_uint32,
                    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                ]
                set_security_info.restype = ctypes.c_uint32
                writable_parent = _kernel32().CreateFileW(
                    parent.path,
                    0x00040000 | 0x00020000 | 0x00000080,  # WRITE_DAC | READ_CONTROL | READ_ATTRIBUTES
                    0x00000001 | 0x00000002 | 0x00000004,
                    None, 3, 0x02000000 | 0x00200000, None,
                )
                writable_value = ctypes.cast(writable_parent, ctypes.c_void_p).value
                self.assertNotIn(writable_value, (None, ctypes.c_void_p(-1).value))
                try:
                    status = set_security_info(
                        ctypes.c_void_p(writable_value), 1, 0x00000004,
                        None, None, dacl, None,
                    )
                    self.assertEqual(status, 0, f"SetSecurityInfo returned {status}")
                finally:
                    _kernel32().CloseHandle(ctypes.c_void_p(writable_value))
                with self.assertRaises(WindowsStagingError):
                    verify_parent_directory_protection(parent, sid)
            finally:
                if descriptor.value:
                    _kernel32().LocalFree(descriptor)
                parent.close()

    def test_unicode_destination_name_publishes_correctly(self) -> None:
        with tempfile.TemporaryDirectory(dir=Path.home()) as temp:
            parent, basename, _ = self._open_parent(temp)
            target = Path(temp) / "灵感数据库.sqlite3"
            try:
                with create_protected_staging(parent, basename) as staging:
                    published = Path(publish_no_replace(staging, target.name))
                    self.assertEqual(published, target)
                    self.assertTrue(target.is_file())
                    self.assertTrue(staging.published)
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
