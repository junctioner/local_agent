"""Portable contract tests for Windows WP02 path primitives."""
from __future__ import annotations

import os
import unittest

from host.clea_host.infrastructure.windows_native_path_guard import (
    WindowsPublisherPathError,
    WindowsPublisherUnsupportedError,
    _validate_local_ntfs_volume,
    open_pinned_local_ntfs_parent,
    validate_local_ntfs_target_path,
)


class WindowsNativePathGuardTests(unittest.TestCase):
    def test_rejects_relative_path(self) -> None:
        with self.assertRaises(WindowsPublisherPathError):
            validate_local_ntfs_target_path("relative\\db.sqlite3")

    def test_rejects_embedded_nul(self) -> None:
        with self.assertRaises(WindowsPublisherPathError):
            validate_local_ntfs_target_path("C:\\data\\bad" + "\x00" + "name.sqlite3")

    def test_rejects_unc_and_device_paths(self) -> None:
        for value in (
            r"\\server\share\db.sqlite3",
            r"\\?\C:\data\db.sqlite3",
            r"\\.\PhysicalDrive0",
        ):
            with self.subTest(value=value), self.assertRaises(WindowsPublisherUnsupportedError):
                validate_local_ntfs_target_path(value)

    def test_rejects_missing_filename_and_ambiguous_basename(self) -> None:
        for value in ("C:\\\\data\\\\", r"C:\\data\\db.sqlite3."):
            with self.subTest(value=value), self.assertRaises(WindowsPublisherPathError):
                validate_local_ntfs_target_path(value)

    def test_rejects_win32_reserved_device_names(self) -> None:
        for name in ("CON", "nul.txt", "AUX.log", "COM1", "LPT9.csv", "CONIN$"):
            with self.subTest(name=name), self.assertRaises(WindowsPublisherPathError):
                validate_local_ntfs_target_path(r"C:\\data\\" + name)

    def test_rejects_win32_invalid_filename_characters(self) -> None:
        for character in ('<', '>', '"', '|', '?', '*', chr(1)):
            with self.subTest(character=repr(character)), self.assertRaises(WindowsPublisherPathError):
                validate_local_ntfs_target_path(r"C:\\data\\bad" + character + ".sqlite3")

    def test_accepts_unicode_and_rejects_overlong_components(self) -> None:
        parent, basename = validate_local_ntfs_target_path(r"C:\data\灵感数据库.sqlite3")
        self.assertEqual(parent, r"C:\data")
        self.assertEqual(basename, "灵感数据库.sqlite3")
        with self.assertRaises(WindowsPublisherPathError):
            validate_local_ntfs_target_path("C:\\data\\" + ("界" * 256) + ".db")

    def test_rejects_paths_that_require_extended_length_namespace(self) -> None:
        path = r"C:\\data\\" + ("segment" * 35) + r"\\fresh.sqlite3"
        with self.assertRaises(WindowsPublisherUnsupportedError):
            validate_local_ntfs_target_path(path)

    def test_rejects_drive_relative_paths(self) -> None:
        with self.assertRaises(WindowsPublisherPathError):
            validate_local_ntfs_target_path(r"C:folder\\fresh.sqlite3")

    def test_rejects_non_ntfs_volume_with_deterministic_volume_probe(self) -> None:
        class FakeKernel:
            def GetDriveTypeW(self, _root):
                return 3

            def GetVolumeInformationW(
                self, _root, _volume, _volume_size, _serial, _max_component,
                _flags, filesystem_name, _filesystem_size,
            ):
                filesystem_name.value = "exFAT"
                return 1

        with self.assertRaises(WindowsPublisherUnsupportedError):
            _validate_local_ntfs_volume(FakeKernel(), "X:\\")

    def test_rejects_network_drive_type_before_filesystem_probe(self) -> None:
        class FakeKernel:
            def GetDriveTypeW(self, _root):
                return 4  # DRIVE_REMOTE

            def GetVolumeInformationW(self, *_args):
                raise AssertionError("network drive must be rejected before volume probing")

        with self.assertRaises(WindowsPublisherUnsupportedError):
            _validate_local_ntfs_volume(FakeKernel(), "Z:\\")
    def test_splits_absolute_drive_path(self) -> None:
        parent, basename = validate_local_ntfs_target_path(r"C:\data\fresh.sqlite3")
        self.assertEqual(parent, r"C:\data")
        self.assertEqual(basename, "fresh.sqlite3")

    @unittest.skipUnless(os.name == "nt", "native HANDLE validation runs only on Windows")
    def test_opens_and_pins_current_temp_parent_on_ntfs(self) -> None:
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as directory:
            parent, basename = open_pinned_local_ntfs_parent(Path(directory) / "new.sqlite3")
            try:
                self.assertEqual(basename, "new.sqlite3")
                self.assertEqual(parent.identity.volume_serial_number > 0, True)
                self.assertEqual(len(parent.identity.file_id), 16)
                self.assertTrue(parent.handle)
            finally:
                parent.close()
