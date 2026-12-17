import sqlite3

import pytest

from host.clea_host.infrastructure.sqlite.bootstrap import SQLiteFreshInstallBootstrap
from host.clea_host.infrastructure.sqlite.connection_factory import SQLiteConnectionFactory
from host.clea_host.infrastructure.sqlite.unit_of_work import (
    SQLiteReadOnlyUnitOfWorkFactory,
    SQLiteUnitOfWorkError,
    SQLiteUnitOfWorkFactory,
)


def make_database(tmp_path):
    path = tmp_path / "clea.db"
    SQLiteFreshInstallBootstrap().initialize(path)
    return path


def test_write_uow_uses_immediate_transaction_and_explicit_commit(tmp_path):
    path = make_database(tmp_path)
    factory = SQLiteUnitOfWorkFactory(path)
    with factory() as uow:
        assert uow._db.in_transaction
        assert uow._db.execute("PRAGMA query_only").fetchone()[0] == 0
        uow._db.execute(
            "INSERT INTO installation_metadata(key, value, updated_at_utc) "
            "VALUES ('test_commit', 'yes', '2026-01-01T00:00:00Z')"
        )
        uow.commit()

    connection = SQLiteConnectionFactory().open_read_only(path)
    try:
        assert connection.execute(
            "SELECT value FROM installation_metadata WHERE key='test_commit'"
        ).fetchone()[0] == "yes"
    finally:
        connection.close()


def test_write_uow_rolls_back_when_not_explicitly_committed(tmp_path):
    path = make_database(tmp_path)
    with SQLiteUnitOfWorkFactory(path)() as uow:
        uow._db.execute(
            "INSERT INTO installation_metadata(key, value, updated_at_utc) "
            "VALUES ('test_rollback', 'no', '2026-01-01T00:00:00Z')"
        )

    connection = SQLiteConnectionFactory().open_read_only(path)
    try:
        assert connection.execute(
            "SELECT 1 FROM installation_metadata WHERE key='test_rollback'"
        ).fetchone() is None
    finally:
        connection.close()


def test_write_uow_rolls_back_on_exception(tmp_path):
    path = make_database(tmp_path)
    with pytest.raises(RuntimeError):
        with SQLiteUnitOfWorkFactory(path)() as uow:
            uow._db.execute(
                "INSERT INTO installation_metadata(key, value, updated_at_utc) "
                "VALUES ('test_exception', 'no', '2026-01-01T00:00:00Z')"
            )
            raise RuntimeError("injected")

    connection = SQLiteConnectionFactory().open_read_only(path)
    try:
        assert connection.execute(
            "SELECT 1 FROM installation_metadata WHERE key='test_exception'"
        ).fetchone() is None
    finally:
        connection.close()


def test_read_only_uow_is_query_only_and_has_no_commit_api(tmp_path):
    path = make_database(tmp_path)
    with SQLiteReadOnlyUnitOfWorkFactory(path)() as uow:
        assert uow._db.in_transaction
        assert uow._db.execute("PRAGMA query_only").fetchone()[0] == 1
        assert not hasattr(uow, "commit")
        with pytest.raises(sqlite3.OperationalError):
            uow._db.execute(
                "INSERT INTO installation_metadata(key, value, updated_at_utc) "
                "VALUES ('forbidden', 'no', '2026-01-01T00:00:00Z')"
            )


def test_write_uow_rejects_second_commit(tmp_path):
    path = make_database(tmp_path)
    with SQLiteUnitOfWorkFactory(path)() as uow:
        uow.commit()
        with pytest.raises(SQLiteUnitOfWorkError):
            uow.commit()


def test_write_uow_rejects_reentry(tmp_path):
    path = make_database(tmp_path)
    uow = SQLiteUnitOfWorkFactory(path)()
    with uow:
        pass
    with pytest.raises(SQLiteUnitOfWorkError):
        with uow:
            pass


def test_factories_do_not_create_missing_database(tmp_path):
    missing = tmp_path / "missing.db"
    with pytest.raises(Exception):
        SQLiteUnitOfWorkFactory(missing)()
    with pytest.raises(Exception):
        SQLiteReadOnlyUnitOfWorkFactory(missing)()
    assert not missing.exists()
