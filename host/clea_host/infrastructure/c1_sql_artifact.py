"""Strict byte-level parser for numbered CLEA SQL migration artifacts."""
from __future__ import annotations

import re


class SqlArtifactRejected(ValueError):
    """A migration SQL artifact violates its byte or statement-marker contract."""


def parse_statement_artifact(
    raw: bytes,
    *,
    expected_count: int,
    marker_width: int = 3,
    artifact_label: str = "SQL",
) -> list[tuple[int, str, str]]:
    """Parse ordered marker-delimited SQL statements without executing a script.

    The caller remains responsible for artifact checksum, manifest identity,
    predecessor admission, parameter binding, transaction and postflight.
    """
    if type(raw) is not bytes or not raw:
        raise SqlArtifactRejected(f"{artifact_label} artifact must be non-empty bytes")
    if marker_width not in (2, 3):
        raise SqlArtifactRejected("statement marker width must be 2 or 3")
    if type(expected_count) is not int or expected_count <= 0:
        raise SqlArtifactRejected("expected statement count must be a positive integer")
    if raw.startswith(b"\xef\xbb\xbf") or b"\r" in raw or not raw.endswith(b"\n"):
        raise SqlArtifactRejected(
            f"{artifact_label} artifact must be BOM-free LF bytes with a final LF"
        )
    try:
        source = raw.decode("ascii", errors="strict")
    except UnicodeDecodeError as exc:
        raise SqlArtifactRejected(f"{artifact_label} artifact must be ASCII") from exc

    digits = "{" + str(marker_width) + "}"
    begin_re = re.compile(
        r"^-- CLEA-STATEMENT ([0-9]" + digits + r") BEGIN: ([A-Za-z0-9_ ]+)$"
    )
    end_re = re.compile(r"^-- CLEA-STATEMENT ([0-9]" + digits + r") END$")
    lines = source.splitlines()
    sections: list[tuple[int, str, str]] = []
    index = 0
    while index < len(lines):
        begin = begin_re.fullmatch(lines[index])
        if begin is None:
            if lines[index].startswith("-- CLEA-STATEMENT"):
                raise SqlArtifactRejected("malformed or unexpected statement marker")
            index += 1
            continue

        number = int(begin.group(1))
        label = begin.group(2)
        if number != len(sections) + 1:
            raise SqlArtifactRejected("statement markers must be consecutive and ordered")
        index += 1
        statement_lines: list[str] = []
        while index < len(lines):
            end = end_re.fullmatch(lines[index])
            if end is not None:
                break
            if lines[index].startswith("-- CLEA-STATEMENT"):
                raise SqlArtifactRejected("nested or malformed statement marker")
            statement_lines.append(lines[index])
            index += 1
        if index >= len(lines):
            raise SqlArtifactRejected(f"missing end marker for statement {number}")
        if int(end.group(1)) != number:
            raise SqlArtifactRejected("statement end marker identity mismatch")

        statement = "\n".join(statement_lines).strip()
        if not statement or not statement.endswith(";"):
            raise SqlArtifactRejected(
                f"statement {number} must be non-empty and end with a semicolon"
            )
        sections.append((number, label, statement))
        index += 1

    if len(sections) != expected_count:
        raise SqlArtifactRejected(
            f"{artifact_label} artifact must contain exactly {expected_count} statements; "
            f"found {len(sections)}"
        )
    return sections
