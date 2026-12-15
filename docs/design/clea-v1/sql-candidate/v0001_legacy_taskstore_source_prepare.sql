-- CLEA WP02 v1 legacy-source preparation candidate.
-- Run ONLY after MigrationRunner proves the exact supported legacy TaskStore
-- source fingerprint: a5b0c4a09348db992e56350452bfee30c4c3ae30e4722edbbac44077403038c5.
-- This file is not valid for empty/v0 or unknown schemas.
-- PRAGMA foreign_keys=ON must be set before BEGIN IMMEDIATE.
-- All three renames are part of the same v1 transaction as v1 baseline DDL,
-- ledger insertion, user_version update and target fingerprint verification.
-- The legacy task_results FK must follow tasks -> legacy_tasks after rename.

ALTER TABLE tasks RENAME TO legacy_tasks;
ALTER TABLE task_conflicts RENAME TO legacy_task_conflicts;
ALTER TABLE task_results RENAME TO legacy_task_results;
