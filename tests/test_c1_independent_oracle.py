from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from scripts.migrations.c1_independent_oracle import (
    admit_ordinal1_schema, admit_ordinal2_schema, counted, digest, frame, inspect_database, record, row, u64, value_bytes,
)


class IndependentOracleCodecTests(unittest.TestCase):
    def test_u64_frame_and_counted_are_big_endian_and_length_prefixed(self):
        self.assertEqual(u64(1).hex(), "0000000000000001")
        self.assertEqual(frame(b"x").hex(), "000000000000000178")
        self.assertEqual(counted([b"x", b"yz"]).hex(),
                         "00000000000000020000000000000001780000000000000002797a")

    def test_value_codec_preserves_storage_classes_and_signed_zero(self):
        self.assertEqual(value_bytes(None).hex(), "000000000000000000")
        self.assertEqual(value_bytes(1).hex(), "0100000000000000080000000000000001")
        self.assertNotEqual(value_bytes(0.0), value_bytes(-0.0))
        self.assertNotEqual(value_bytes(1), value_bytes("1"))
        self.assertEqual(value_bytes(b"x")[0], 4)

    def test_record_and_row_have_distinct_markers_and_ordinals(self):
        self.assertTrue(record((("a", 1),)).startswith(b"CRD1"))
        self.assertTrue(row((1,)).startswith(b"ROW1"))
        self.assertNotEqual(record((("a", 1),)), row((1,)))

    def test_domain_digest_is_stable_and_domain_separated(self):
        self.assertNotEqual(digest("DOMAIN-A", b"x"), digest("DOMAIN-B", b"x"))

    def test_read_only_database_inventory_emits_intermediate_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "oracle.sqlite"
            db = sqlite3.connect(path)
            db.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY, value TEXT) STRICT")
            db.execute("INSERT INTO sample VALUES (1, 'one')")
            db.commit()
            db.close()
            result = inspect_database(path, sqlite3.sqlite_version_info)
            self.assertEqual(result["encoding"], "UTF-8")
            self.assertEqual(result["schema_object_count"], 1)
            self.assertGreater(result["introspection_group_count"], 0)
            self.assertTrue(result["schema_inventory_sha256"])
            self.assertTrue(all("record_count" in group for group in result["introspection_groups"]))
            self.assertEqual(
                result["schema_object_stream"]["byte_length"],
                len(bytes.fromhex(result["schema_object_stream"]["hex"])),
            )
            self.assertEqual(result["database_file_sha256_before"], result["database_file_sha256_after"])

    def test_ordinal2_schema_admission_rejects_unrelated_database(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "not-c1.sqlite"
            db = sqlite3.connect(path)
            db.execute("PRAGMA user_version=1")
            db.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY) STRICT")
            db.commit()
            db.close()
            connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
            try:
                connection.execute("PRAGMA query_only=ON")
                with self.assertRaisesRegex(RuntimeError, "application table inventory mismatch"):
                    admit_ordinal1_schema(connection)
            finally:
                connection.close()

    def test_runtime_mismatch_is_rejected_before_reading_database(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty.sqlite"
            sqlite3.connect(path).close()
            wrong = (0, 0, 0)
            with self.assertRaisesRegex(RuntimeError, "runtime mismatch"):
                inspect_database(path, wrong)


if __name__ == "__main__":
    unittest.main()


class IndependentInventoryProjectionTests(unittest.TestCase):
    def test_ledger_projection_excludes_operational_fields_and_retains_identity(self):
        from scripts.migrations.c1_independent_oracle import build_ledger_projection
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ledger.sqlite"
            db = sqlite3.connect(path)
            db.execute("""CREATE TABLE c1_migration_ledger (
                lineage_id TEXT, ordinal INTEGER, artifact_id TEXT, artifact_sha256 TEXT,
                predecessor_ordinal INTEGER, predecessor_artifact_id TEXT,
                predecessor_artifact_sha256 TEXT, pre_fingerprint_sha256 TEXT,
                post_fingerprint_sha256 TEXT, applied_at_utc TEXT,
                manifest_digest_sha256 TEXT
            )""")
            values = ("lineage", 1, "artifact", "a" * 64, None, None, None,
                      "b" * 64, "c" * 64, "2026-01-01T00:00:00Z", "d" * 64)
            db.execute("INSERT INTO c1_migration_ledger VALUES (?,?,?,?,?,?,?,?,?,?,?)", values)
            db.commit()
            first = build_ledger_projection(db)
            db.execute("""UPDATE c1_migration_ledger
                SET pre_fingerprint_sha256=?, post_fingerprint_sha256=?,
                    applied_at_utc=?, manifest_digest_sha256=?""",
                ("e" * 64, "f" * 64, "2026-02-01T00:00:00Z", "0" * 64))
            second = build_ledger_projection(db)
            self.assertEqual(first["row_count"], 1)
            self.assertEqual(first["digest"], second["digest"])
            db.execute("UPDATE c1_migration_ledger SET artifact_id='changed'")
            third = build_ledger_projection(db)
            self.assertNotEqual(second["digest"], third["digest"])
            db.close()

    def test_metadata_inventory_binds_exact_scope_and_ledger_child(self):
        from scripts.migrations.c1_independent_oracle import (
            build_metadata_inventory, build_ledger_projection,
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "metadata.sqlite"
            db = sqlite3.connect(path)
            db.execute("CREATE TABLE c1_lineage_state (state_id INTEGER, lineage_id TEXT, lineage_contract_version TEXT, manifest_format_version TEXT, bootstrap_artifact_id TEXT, baseline_id TEXT, status TEXT, manifest_digest_sha256 TEXT, pre_bootstrap_fingerprint_sha256 TEXT, post_bootstrap_fingerprint_sha256 TEXT, created_at_utc TEXT)")
            db.execute("CREATE TABLE c1_migration_ledger (lineage_id TEXT, ordinal INTEGER, artifact_id TEXT, artifact_sha256 TEXT, predecessor_ordinal INTEGER, predecessor_artifact_id TEXT, predecessor_artifact_sha256 TEXT, pre_fingerprint_sha256 TEXT, post_fingerprint_sha256 TEXT, applied_at_utc TEXT, manifest_digest_sha256 TEXT)")
            db.execute("CREATE TABLE c1_source_disposition (state_id INTEGER, disposition TEXT, inventory_digest_sha256 TEXT, baseline_id TEXT, contract_version TEXT, classified_at_utc TEXT)")
            db.execute("CREATE TABLE c1_source_disposition_history (transition_id TEXT, from_disposition TEXT, to_disposition TEXT, inventory_digest_sha256 TEXT, contract_id TEXT, operation_id TEXT, occurred_at_utc TEXT)")
            db.execute("CREATE TABLE c1_source_inventory (inventory_id INTEGER, source_object_name TEXT, source_object_type TEXT, source_schema_sql_sha256 TEXT, row_count INTEGER, typed_content_digest_sha256 TEXT, inventory_format_version TEXT, inventory_digest_sha256 TEXT)")
            db.execute("CREATE TABLE installation_metadata (key TEXT, value TEXT, updated_at_utc TEXT)")
            db.execute("INSERT INTO c1_migration_ledger VALUES ('L',1,'A','" + "a"*64 + "',NULL,NULL,NULL,'" + "b"*64 + "','" + "c"*64 + "','t','" + "d"*64 + "')")
            db.commit()
            inventory = build_metadata_inventory(db, "ORDINAL_1_PRE")
            ledger = build_ledger_projection(db)
            self.assertEqual(inventory["pair_count"], 5)
            self.assertEqual(inventory["ledger_projection_digest"], ledger["digest"])
            self.assertEqual(inventory["digest"], build_metadata_inventory(db, "ORDINAL_1_PRE")["digest"])
            with self.assertRaisesRegex(ValueError, "unknown fingerprint scope"):
                build_metadata_inventory(db, "ORDINAL_3")
            db.close()

    def test_ordinal1_active_inventory_is_explicit_zero_pair_digest(self):
        from scripts.migrations.c1_independent_oracle import build_active_inventory
        with tempfile.TemporaryDirectory() as directory:
            db = sqlite3.connect(Path(directory) / "empty.sqlite")
            result = build_active_inventory(db, "ORDINAL_1_PRE")
            self.assertEqual(result["pair_count"], 0)
            self.assertEqual(result["payload"], counted([]))
            self.assertEqual(result["digest"], digest("CLEA-SQLITE-ACTIVE-INVENTORY", counted([])))
            db.close()

    def test_semantic_envelope_has_exact_fifteen_key_jcs_shape(self):
        import json
        from scripts.migrations.c1_independent_oracle import build_semantic_envelope
        raw, fingerprint = build_semantic_envelope(
            scope="ORDINAL_1_PRE", lineage_id="L", ordinal=1, user_version=1,
            source_disposition="NO_LEGACY_SOURCE", schema_digest=b"a"*32,
            source_digest=b"b"*32, active_digest=b"c"*32, metadata_digest=b"d"*32,
            ledger_digest=b"e"*32, active_business_table_count=0,
        )
        envelope = json.loads(raw)
        self.assertEqual(len(envelope), 15)
        self.assertEqual(raw, json.dumps(envelope, ensure_ascii=False, sort_keys=True,
                                         separators=(",", ":")).encode("utf-8"))
        self.assertEqual(len(fingerprint), 32)




class OrdinalSchemaBoundaryTests(unittest.TestCase):
    def test_ordinal2_admission_requires_physical_user_version_two(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ordinal1.sqlite"
            db = sqlite3.connect(path)
            db.execute("PRAGMA user_version=1")
            db.commit()
            db.close()
            connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
            try:
                connection.execute("PRAGMA query_only=ON")
                with self.assertRaisesRegex(RuntimeError, "physical user_version mismatch"):
                    admit_ordinal2_schema(connection)
            finally:
                connection.close()

    def test_ordinal1_admission_rejects_unexpected_explicit_index(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "unexpected.sqlite"
            db = sqlite3.connect(path)
            db.execute("PRAGMA user_version=1")
            db.execute("CREATE TABLE c1_lineage_state (id INTEGER) STRICT")
            db.execute("CREATE INDEX unexpected_idx ON c1_lineage_state(id)")
            db.commit()
            db.close()
            connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
            try:
                connection.execute("PRAGMA query_only=ON")
                with self.assertRaisesRegex(RuntimeError, "application table inventory mismatch"):
                    admit_ordinal1_schema(connection)
            finally:
                connection.close()


class IndependentFailClosedProfileTests(unittest.TestCase):
    def test_nonempty_source_inventory_is_not_misrepresented_as_verified(self):
        from scripts.migrations.c1_independent_oracle import build_source_inventory
        with tempfile.TemporaryDirectory() as directory:
            db = sqlite3.connect(Path(directory) / "source.sqlite")
            db.execute("""CREATE TABLE c1_source_inventory (
                inventory_id INTEGER, source_object_name TEXT, source_object_type TEXT,
                source_schema_sql_sha256 TEXT, row_count INTEGER,
                typed_content_digest_sha256 TEXT, inventory_format_version TEXT,
                inventory_digest_sha256 TEXT
            )""")
            db.execute("""INSERT INTO c1_source_inventory VALUES
                (1, 'legacy_items', 'table', ?, 0, ?, 'source-v1', ?)""",
                ("a" * 64, "b" * 64, "c" * 64))
            with self.assertRaisesRegex(RuntimeError, "outside the admitted fresh-baseline profile"):
                build_source_inventory(db)
            db.close()

    def test_envelope_rejects_wrong_ordinal_for_scope(self):
        from scripts.migrations.c1_independent_oracle import build_semantic_envelope
        with self.assertRaisesRegex(ValueError, "ordinal and user_version"):
            build_semantic_envelope(
                scope="ORDINAL_1_PRE", lineage_id="L", ordinal=2, user_version=1,
                source_disposition="NO_LEGACY_SOURCE", schema_digest=b"a"*32,
                source_digest=b"b"*32, active_digest=b"c"*32, metadata_digest=b"d"*32,
                ledger_digest=b"e"*32, active_business_table_count=0,
            )

    def test_envelope_rejects_non_sha256_component_width(self):
        from scripts.migrations.c1_independent_oracle import build_semantic_envelope
        with self.assertRaisesRegex(ValueError, "raw 32-byte SHA-256"):
            build_semantic_envelope(
                scope="ORDINAL_1_PRE", lineage_id="L", ordinal=1, user_version=1,
                source_disposition="NO_LEGACY_SOURCE", schema_digest=b"a"*31,
                source_digest=b"b"*32, active_digest=b"c"*32, metadata_digest=b"d"*32,
                ledger_digest=b"e"*32, active_business_table_count=0,
            )


class HierarchicalDigestNodeTests(unittest.TestCase):
    def test_table_descriptor_and_table_nodes_use_normative_domains(self):
        from scripts.migrations.c1_independent_oracle import build_table_digest_nodes
        descriptor = record((("table_name", "sample"), ("column_count", 1)))
        data_digest = b"z" * 32
        nodes = build_table_digest_nodes(descriptor, data_digest)
        self.assertEqual(nodes["descriptor_digest"], digest(
            "CLEA-SQLITE-TABLE-DESCRIPTOR", descriptor
        ))
        expected_payload = counted((descriptor, data_digest))
        self.assertEqual(nodes["table_payload"], expected_payload)
        self.assertEqual(nodes["table_digest"], digest("CLEA-SQLITE-TABLE", expected_payload))

    def test_table_node_rejects_non_sha256_child(self):
        from scripts.migrations.c1_independent_oracle import build_table_digest_nodes
        with self.assertRaisesRegex(ValueError, "raw 32-byte SHA-256"):
            build_table_digest_nodes(b"descriptor", b"short")



class JcsEnvelopeCanonicalizationTests(unittest.TestCase):
    def test_envelope_string_escaping_matches_rfc8785_scalar_rules(self):
        from scripts.migrations.c1_independent_oracle import build_semantic_envelope
        raw, _ = build_semantic_envelope(
            scope="ORDINAL_1_PRE", lineage_id='A"\\\n\t\x01€😀', ordinal=1,
            user_version=1, source_disposition="NO_LEGACY_SOURCE",
            schema_digest=b"a"*32, source_digest=b"b"*32, active_digest=b"c"*32,
            metadata_digest=b"d"*32, ledger_digest=b"e"*32,
            active_business_table_count=0,
        )
        self.assertIn(b'"lineage_id":"A\\\"\\\\\\n\\t\\u0001\xe2\x82\xac\xf0\x9f\x98\x80"', raw)
        self.assertEqual(raw, raw.decode("utf-8").encode("utf-8"))

    def test_envelope_properties_are_sorted_and_integrity_object_is_canonical(self):
        from scripts.migrations.c1_independent_oracle import build_semantic_envelope
        raw, _ = build_semantic_envelope(
            scope="ORDINAL_1_PRE", lineage_id="L", ordinal=1, user_version=1,
            source_disposition="NO_LEGACY_SOURCE", schema_digest=b"a"*32,
            source_digest=b"b"*32, active_digest=b"c"*32, metadata_digest=b"d"*32,
            ledger_digest=b"e"*32, active_business_table_count=0,
        )
        self.assertTrue(raw.startswith(b'{"active_business_table_count_decimal":'))
        self.assertIn(b'"integrity_results":{"foreign_key_check":"PASS","quick_check":"ok"}', raw)


class IndependentJcsStringVectorTests(unittest.TestCase):
    def test_rfc8785_escaped_string_vector_without_production_imports(self):
        from scripts.migrations.c1_independent_oracle import _jcs_quote_string
        value = "\b\t\n\f\r\x00\"\\/"
        self.assertEqual(
            _jcs_quote_string(value),
            r'"\b\t\n\f\r\u0000\"\\/"',
        )

    def test_rfc8785_unicode_scalar_string_vector(self):
        from scripts.migrations.c1_independent_oracle import _jcs_quote_string
        self.assertEqual(_jcs_quote_string("€😀"), '"€😀"')
        with self.assertRaisesRegex(ValueError, "Unicode scalar"):
            _jcs_quote_string(chr(0xD800))

    def test_jcs_string_object_requires_ascii_keys_and_string_values(self):
        from scripts.migrations.c1_independent_oracle import _jcs_serialize_string_object
        self.assertEqual(
            _jcs_serialize_string_object({"z": "last", "a": "first"}),
            '{"a":"first","z":"last"}',
        )
        with self.assertRaisesRegex(ValueError, "ASCII"):
            _jcs_serialize_string_object({"é": "value"})
        with self.assertRaisesRegex(ValueError, "string"):
            _jcs_serialize_string_object({"a": 1})


class DigestPreimageEvidenceTests(unittest.TestCase):
    def test_domain_separated_preimage_is_exact_and_digest_uses_it(self):
        import hashlib
        from scripts.migrations.c1_independent_oracle import digest, digest_preimage, u64
        payload = b"abc"
        expected = b"TEST-DOMAIN\x00v1\x00" + u64(3) + payload
        self.assertEqual(
            expected.hex(),
            "544553542d444f4d41494e007631000000000000000003616263",
        )
        self.assertEqual(digest_preimage("TEST-DOMAIN", payload), expected)
        self.assertEqual(digest("TEST-DOMAIN", payload), hashlib.sha256(expected).digest())


class RowDigestPreimageTests(unittest.TestCase):
    def test_projected_row_stream_exposes_exact_row_preimages(self):
        import hashlib
        from scripts.migrations.c1_independent_oracle import (
            digest_preimage, _projected_row_stream_evidence,
        )
        import sqlite3
        connection = sqlite3.connect(":memory:")
        try:
            connection.execute("CREATE TABLE sample (value TEXT) STRICT")
            connection.execute("INSERT INTO sample VALUES ('x')")
            evidence = _projected_row_stream_evidence(connection, "sample", ("value",))
            self.assertEqual(len(evidence["row_preimages"]), 1)
            self.assertEqual(
                hashlib.sha256(evidence["row_preimages"][0]).digest(),
                evidence["row_digests"][0],
            )
            self.assertEqual(
                evidence["row_preimages"][0],
                digest_preimage("CLEA-SQLITE-ROW", evidence["rows"][0]),
            )
        finally:
            connection.close()


c
l
a
s
s
 
J
s
o
n
E
v
i
d
e
n
c
e
E
n
c
o
d
i
n
g
T
e
s
t
s
(
u
n
i
t
t
e
s
t
.
T
e
s
t
C
a
s
e
)
:


 
 
 
 
d
e
f
 
t
e
s
t
_
b
y
t
e
_
v
a
l
u
e
s
_
a
r
e
_
l
o
s
s
l
e
s
s
_
h
e
x
_
w
i
t
h
_
e
x
a
c
t
_
l
e
n
g
t
h
s
(
s
e
l
f
)
:


 
 
 
 
 
 
 
 
f
r
o
m
 
s
c
r
i
p
t
s
.
m
i
g
r
a
t
i
o
n
s
.
c
1
_
i
n
d
e
p
e
n
d
e
n
t
_
o
r
a
c
l
e
 
i
m
p
o
r
t
 
e
n
c
o
d
e
_
e
v
i
d
e
n
c
e
_
t
r
e
e


 
 
 
 
 
 
 
 
s
o
u
r
c
e
 
=
 
{


 
 
 
 
 
 
 
 
 
 
 
 
"
p
a
y
l
o
a
d
"
:
 
b
"
\
x
0
0
a
b
c
"
,


 
 
 
 
 
 
 
 
 
 
 
 
"
n
e
s
t
e
d
"
:
 
[
b
"
"
,
 
{
"
p
r
e
i
m
a
g
e
"
:
 
b
"
\
x
f
f
\
x
0
0
"
}
]
,


 
 
 
 
 
 
 
 
 
 
 
 
"
c
o
u
n
t
"
:
 
2
,


 
 
 
 
 
 
 
 
 
 
 
 
"
o
k
"
:
 
T
r
u
e
,


 
 
 
 
 
 
 
 
}


 
 
 
 
 
 
 
 
e
n
c
o
d
e
d
 
=
 
e
n
c
o
d
e
_
e
v
i
d
e
n
c
e
_
t
r
e
e
(
s
o
u
r
c
e
)


 
 
 
 
 
 
 
 
s
e
l
f
.
a
s
s
e
r
t
E
q
u
a
l
(
e
n
c
o
d
e
d
[
"
p
a
y
l
o
a
d
"
]
,
 
{
"
h
e
x
"
:
 
"
0
0
6
1
6
2
6
3
"
,
 
"
b
y
t
e
_
l
e
n
g
t
h
"
:
 
4
}
)


 
 
 
 
 
 
 
 
s
e
l
f
.
a
s
s
e
r
t
E
q
u
a
l
(
e
n
c
o
d
e
d
[
"
n
e
s
t
e
d
"
]
[
0
]
,
 
{
"
h
e
x
"
:
 
"
"
,
 
"
b
y
t
e
_
l
e
n
g
t
h
"
:
 
0
}
)


 
 
 
 
 
 
 
 
s
e
l
f
.
a
s
s
e
r
t
E
q
u
a
l
(
e
n
c
o
d
e
d
[
"
n
e
s
t
e
d
"
]
[
1
]
[
"
p
r
e
i
m
a
g
e
"
]
,


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
{
"
h
e
x
"
:
 
"
f
f
0
0
"
,
 
"
b
y
t
e
_
l
e
n
g
t
h
"
:
 
2
}
)


 
 
 
 
 
 
 
 
s
e
l
f
.
a
s
s
e
r
t
E
q
u
a
l
(
e
n
c
o
d
e
d
[
"
c
o
u
n
t
"
]
,
 
2
)


 
 
 
 
 
 
 
 
s
e
l
f
.
a
s
s
e
r
t
I
s
(
e
n
c
o
d
e
d
[
"
o
k
"
]
,
 
T
r
u
e
)


 
 
 
 
 
 
 
 
s
e
l
f
.
a
s
s
e
r
t
E
q
u
a
l
(
s
o
u
r
c
e
[
"
p
a
y
l
o
a
d
"
]
,
 
b
"
\
x
0
0
a
b
c
"
)


 
 
 
 
 
 
 
 
r
e
v
e
r
s
e
 
=
 
{


 
 
 
 
 
 
 
 
 
 
 
 
"
o
k
"
:
 
T
r
u
e
,


 
 
 
 
 
 
 
 
 
 
 
 
"
c
o
u
n
t
"
:
 
2
,


 
 
 
 
 
 
 
 
 
 
 
 
"
n
e
s
t
e
d
"
:
 
[
b
"
"
,
 
{
"
p
r
e
i
m
a
g
e
"
:
 
b
"
\
x
f
f
\
x
0
0
"
}
]
,


 
 
 
 
 
 
 
 
 
 
 
 
"
p
a
y
l
o
a
d
"
:
 
b
"
\
x
0
0
a
b
c
"
,


 
 
 
 
 
 
 
 
}


 
 
 
 
 
 
 
 
s
e
l
f
.
a
s
s
e
r
t
E
q
u
a
l
(


 
 
 
 
 
 
 
 
 
 
 
 
l
i
s
t
(
e
n
c
o
d
e
_
e
v
i
d
e
n
c
e
_
t
r
e
e
(
r
e
v
e
r
s
e
)
)
,


 
 
 
 
 
 
 
 
 
 
 
 
[
"
c
o
u
n
t
"
,
 
"
n
e
s
t
e
d
"
,
 
"
o
k
"
,
 
"
p
a
y
l
o
a
d
"
]
,


 
 
 
 
 
 
 
 
)




 
 
 
 
d
e
f
 
t
e
s
t
_
u
n
s
u
p
p
o
r
t
e
d
_
e
v
i
d
e
n
c
e
_
t
y
p
e
s
_
f
a
i
l
_
c
l
o
s
e
d
(
s
e
l
f
)
:


 
 
 
 
 
 
 
 
f
r
o
m
 
s
c
r
i
p
t
s
.
m
i
g
r
a
t
i
o
n
s
.
c
1
_
i
n
d
e
p
e
n
d
e
n
t
_
o
r
a
c
l
e
 
i
m
p
o
r
t
 
e
n
c
o
d
e
_
e
v
i
d
e
n
c
e
_
t
r
e
e


 
 
 
 
 
 
 
 
w
i
t
h
 
s
e
l
f
.
a
s
s
e
r
t
R
a
i
s
e
s
R
e
g
e
x
(
T
y
p
e
E
r
r
o
r
,
 
"
u
n
s
u
p
p
o
r
t
e
d
 
o
r
a
c
l
e
 
e
v
i
d
e
n
c
e
"
)
:


 
 
 
 
 
 
 
 
 
 
 
 
e
n
c
o
d
e
_
e
v
i
d
e
n
c
e
_
t
r
e
e
(
o
b
j
e
c
t
(
)
)


 
 
 
 
 
 
 
 
w
i
t
h
 
s
e
l
f
.
a
s
s
e
r
t
R
a
i
s
e
s
R
e
g
e
x
(
T
y
p
e
E
r
r
o
r
,
 
"
m
a
p
p
i
n
g
 
k
e
y
s
 
m
u
s
t
 
b
e
 
s
t
r
i
n
g
s
"
)
:


 
 
 
 
 
 
 
 
 
 
 
 
e
n
c
o
d
e
_
e
v
i
d
e
n
c
e
_
t
r
e
e
(
{
1
:
 
"
n
o
t
 
a
 
J
S
O
N
 
o
b
j
e
c
t
 
k
e
y
"
}
)

