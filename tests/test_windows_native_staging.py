"""Windows integration tests for protected WP02 staging."""
from __future__ import annotations

import ctypes
import os
import tempfile
import unittest
from pathlib import Path

from host.clea_host.infrastructure.windows_native_path_guard import (
    open_pinned_local_ntfs_parent,
)
from host.clea_host.infrastructure.windows_native_staging import (
    _advapi32,
    _current_user_sid,
    _kernel32,
    _verify_protected_dacl,
    create_protected_staging,
)


@unittest.skipUnless(os.name == "nt", "native DACL and HANDLE tests run only on Windows")
class WindowsNativeStagingTests(unittest.TestCase):
    def test_rejects_ambiguous_target_basename(self) -> None:
        from host.clea_host.infrastructure.windows_native_staging import WindowsStagingError

        with tempfile.TemporaryDirectory(dir=Path.home()) as temp:
            parent, _ = open_pinned_local_ntfs_parent(Path(temp) / "target.sqlite3")
            try:
                with self.assertRaises(WindowsStagingError):
                    create_protected_staging(parent, "..")
            finally:
                parent.close()

    def test_creates_same_volume_staging_with_protected_dacl_and_exclusive_file(self) -> None:
        with tempfile.TemporaryDirectory(dir=Path.home()) as temp:
            target = Path(temp) / "target.sqlite3"
            parent, basename = open_pinned_local_ntfs_parent(target)
            try:
                with create_protected_staging(parent, basename) as staging:
                    self.assertTrue(Path(staging.database_path).is_file())
                    self.assertEqual(
                        staging.database_identity.volume_serial_number,
                        parent.identity.volume_serial_number,
                    )
                    self.assertEqual(len(staging.database_identity.file_id), 16)
                    self.assertTrue(staging.database_handle)
                    staging.revalidate()
                    sid = _current_user_sid(_advapi32(), _kernel32())
                    _verify_protected_dacl(_advapi32(), staging.database_handle, sid)

                    # CREATE_NEW must reject the already-created staging database.
                    kernel32 = _kernel32()
                    collision = kernel32.CreateFileW(
                        staging.database_path, 0x80000000, 0x00000001 | 0x00000002,
                        None, 1, 0x00000080, None,
                    )
                    value = ctypes.cast(collision, ctypes.c_void_p).value if collision else None
                    self.assertIn(value, (None, ctypes.c_void_p(-1).value))
                    self.assertIn(ctypes.get_last_error(), (80, 183))
            finally:
                parent.close()


if __name__ == "__main__":
    unittest.main()
