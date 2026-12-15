-- CLEA WP02 v2 empty-source path.
-- This migration is intentionally a schema no-op for a freshly initialized
-- empty/v0 database. The Runner MUST still insert schema_migrations.version=2,
-- set PRAGMA user_version=2, and verify the unchanged target fingerprint in
-- the same migration transaction.
-- Do NOT run this path on a legacy TaskStore source. Known legacy sources use
-- v0002_legacy_taskstore_import.sql after v1's guarded table renames.

SELECT 1;
