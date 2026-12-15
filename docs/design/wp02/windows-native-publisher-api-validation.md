# WP02 Windows Native Publisher — API Validation Addendum

**Status:** API/documentation review complete; implementation and Windows runtime verification remain pending.  
**Target branch:** \`design/clea-v1-b01-ddl\`  
**Related design:** \`docs/design/wp02/windows-native-publisher-design.md\`

## 1. Decision summary

The proposed Windows handle-relative, no-overwrite publication mechanism is supported by documented Win32/Windows file-system interfaces, subject to these constraints:

1. Use \`SetFileInformationByHandle(source, FileRenameInfoEx, ...)\` and the Windows SDK \`FILE_RENAME_INFO\` definition. Do not hand-roll or guess the structure layout.
2. Set the Ex \`Flags\` field to zero. Without \`FILE_RENAME_REPLACE_IF_EXISTS\`, a destination-name collision MUST fail.
3. Set \`RootDirectory\` to the retained target-parent directory handle and pass only a simple destination basename.
4. Source and destination must be on the same volume.
5. The protocol specification requires \`RootDirectory = 0\` for network operations. Thus this pinned-directory-handle strategy is local-volume-only. UNC/SMB/network destinations must fail closed.
6. The staging location must be on the target volume. A per-user AppData staging root on another drive cannot be renamed into the target directory.
7. \`FlushFileBuffers\` flushes buffered file data; its documentation does not establish power-loss durability of the parent directory's subsequent rename metadata.

## 2. Verified API contract

### 2.1 Rename class and no-replace semantics

Microsoft documents \`FileRenameInfoEx\` as a \`FILE_INFO_BY_HANDLE_CLASS\` value used with \`SetFileInformationByHandle\`. The Windows protocol specification defines Ex \`Flags\` as a 32-bit field. \`FILE_RENAME_REPLACE_IF_EXISTS\` is bit \`0x00000001\`; when absent, a destination-name collision MUST cause the rename to fail.

Implementation requirements:

- Select \`FileRenameInfoEx\` from the SDK enum; do not hardcode its numeric ordinal.
- Zero-initialize the entire variable-length input buffer.
- Keep \`Flags == 0\`; never enable replacement.
- Set \`RootDirectory\` to the pinned target-parent handle.
- Set \`FileNameLength\` to the UTF-16 basename byte count, excluding a NUL terminator.
- Supply only a validated basename; reject separators, \`.\`, \`..\`, embedded NUL, and path syntax.
- Treat collision and unsupported-class errors as publication failure. Never fall back to an overwriting API.

Sources:
- https://learn.microsoft.com/en-us/windows/win32/api/minwinbase/ne-minwinbase-file_info_by_handle_class
- https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_rename_info
- https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-fscc/4217551b-d2c0-42cb-9dc1-69a716cf6d0c

### 2.2 Structure layout

The Win32 SDK declaration exposes a union containing \`BOOLEAN ReplaceIfExists\` / \`DWORD Flags\`, followed by a compatibility \`BOOLEAN ReplaceIfExists\`, then \`HANDLE RootDirectory\`, \`DWORD FileNameLength\`, and variable-length \`WCHAR FileName[1]\`. The protocol specification describes the corresponding Ex layout as \`Flags\`, a reserved four-byte alignment field, \`RootDirectory\`, \`FileNameLength\`, and variable UTF-16 name data.

The compatibility byte/reserved alignment means manually guessing offsets is unsafe, especially across 32-bit and 64-bit builds. Use the SDK declaration and \`offsetof(FILE_RENAME_INFO, FileName)\` for allocation/placement. Add compile-time checks for offsets and alignment on every supported architecture. If the compiler/SDK combination cannot express the documented structure unambiguously, stop and resolve that discrepancy before implementation.

Sources:
- https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_rename_info
- https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-fscc/4217551b-d2c0-42cb-9dc1-69a716cf6d0c

### 2.3 Relative directory handle and volume boundary

Windows file-system documentation describes a relative target name by placing the target directory handle in \`RootDirectory\` and supplying a simple filename. It also states that a file rename can occur only within one volume. The MS-FSCC protocol text additionally states that \`RootDirectory\` MUST be zero for network operations.

Consequences:

- Compare source staging-file and target-parent volume identity before publication.
- Refuse if the volume identities differ.
- Refuse UNC/network paths for this implementation; do not pass a nonzero \`RootDirectory\` to a network operation.
- Initially support only local NTFS and/or ReFS after each filesystem passes the acceptance suite. Other local filesystems remain unsupported until tested.
- Create the protected staging directory on the target volume. If that cannot be established, refuse publication.

Sources:
- https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntifs/ns-ntifs-_file_rename_information
- https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-fscc/4217551b-d2c0-42cb-9dc1-69a716cf6d0c

### 2.4 Identity checks

\`FILE_ID_INFO\` contains a volume serial number and a 128-bit file ID. Microsoft documents the pair as the identity used to compare whether two open handles refer to the same file on one computer.

Use \`GetFileInformationByHandleEx(FileIdInfo)\` on retained handles before and after publication. Compare both fields; do not compare only the file ID. Treat unsupported or unavailable identity queries as fail-closed conditions.

Sources:
- https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_id_info
- https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getfileinformationbyhandleex

### 2.5 Flush semantics

\`FlushFileBuffers\` requires \`GENERIC_WRITE\` and flushes buffered information for the file handle. Its documentation does not establish that calling it on the database file makes the parent directory's subsequent rename metadata power-loss durable.

Therefore:
- Flush the finalized database file where handle rights and filesystem support permit.
- Do not describe this as proof of durable directory-entry publication.
- Treat rename atomicity and power-loss durability as separate properties.
- Keep interruption testing in the acceptance plan; claim a durability guarantee only when supported by authoritative filesystem documentation and tests.

Source:
- https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-flushfilebuffers

## 3. Required v13 design corrections

| Item | Previous assumption | Required correction |
|---|---|---|
| Staging location | Private per-user staging root | Private staging root must also be on target volume |
| Destination filesystem | Generic Windows target parent | Initially support only tested local NTFS/ReFS; reject UNC/network |
| Rename buffer | FILE_RENAME_INFO-compatible buffer | SDK \`FILE_RENAME_INFO\`, Ex class, \`offsetof\` allocation, architecture-specific ABI checks |
| Rename flags | No-replace implied by flags zero | Explicit invariant: Ex Flags exactly zero; no replace-capable fallback |
| Durability claim | Flush then rename | Flush is not proof of parent-directory rename durability |
| Identity | File identity recheck | Compare VolumeSerialNumber and 128-bit FileId |

## 4. Windows acceptance additions

Add these cases to the existing W01–W16 suite:

- **W17 — cross-volume staging:** stage on a different volume from target; publisher rejects before rename.
- **W18 — same-volume staging:** protected staging and target share a volume; handle-relative no-replace rename succeeds on each explicitly supported filesystem.
- **W19 — target collision:** create target after preflight but before rename; rename fails and existing target bytes remain unchanged.
- **W20 — UNC/network target:** publisher rejects before entering the handle-relative rename path.
- **W21 — structure ABI:** x64 (and x86 only if supported) checks validate SDK field offsets, alignment, variable-name buffer sizing, Unicode basename handling, and Ex invocation.
- **W22 — durability evidence:** test process termination and simulated interruption around finalize/rename; report observations without converting them into an undocumented power-loss guarantee.

## 5. Implementation gate

The API review supports proceeding to a native prototype, but does not establish implementation or runtime correctness. Before WP02 runner integration:

1. Decide whether x86 is supported; otherwise explicitly make the publisher x64-only.
2. Implement SDK-backed structure construction and compile-time ABI assertions.
3. Implement same-volume staging selection and explicit UNC/network rejection.
4. Implement handle-relative no-replace rename with zero flags.
5. Run W01–W22 on Windows 11 against every supported filesystem.
6. Verify the exact SQLite 3.37.0 runtime separately.

**Current status:** documentation/API semantics checked; no Windows implementation, Windows test result, or SQLite 3.37.0 runtime result is claimed by this addendum.
