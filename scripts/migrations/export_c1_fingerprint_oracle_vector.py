from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from test_c1_semantic_fingerprint_sqlite import C1Ordinal1FingerprintCollectorTests  # noqa: E402


def main() -> None:
    connection, expected = C1Ordinal1FingerprintCollectorTests()._database()
    try:
        from host.clea_host.infrastructure.c1_semantic_fingerprint_sqlite import (
            fingerprint_ordinal1_pre,
        )

        result = fingerprint_ordinal1_pre(
            connection, expected_operational_fields=expected
        )
        print(json.dumps({
            "envelope": result["envelope"],
            "canonical_envelope_hex": result["canonical_envelope_bytes"].hex(),
            "fingerprint_sha256": result["fingerprint_sha256"],
        }, separators=(",", ":"), ensure_ascii=False))
    finally:
        connection.close()


if __name__ == "__main__":
    main()
