"""Tests for DATABASE_URL configuration (SQLite default, PostgreSQL, MySQL) and negation-history separation."""

import pytest
from app.models.database import Database
from app.services.ner_service import ner_service
from app.services.negation_service import negation_service


def test_sqlite_default_and_execution(tmp_path):
    db_file = tmp_path / "custom_test.db"
    mgr = Database(f"sqlite:///{db_file}")
    assert mgr.engine_type == "sqlite"
    assert mgr.sqlite_path == db_file

    mgr.execute_query("CREATE TABLE items (id SERIAL PRIMARY KEY, active BOOLEAN, ts TIMESTAMP WITH TIME ZONE)", commit=True)
    row_id = mgr.execute_query("INSERT INTO items (active, ts) VALUES (%s, CURRENT_TIMESTAMP)", (True,), commit=True)
    assert row_id == 1
    row = mgr.execute_query("SELECT * FROM items WHERE id = %s", (row_id,), fetch_one=True)
    assert row["active"] == 1


def test_postgresql_url_configuration():
    mgr = Database("postgresql://clinical_user:secret@db.internal:5433/clinical_doc_db")
    assert mgr.engine_type == "postgresql"
    assert mgr._pg_dsn == "postgresql://clinical_user:secret@db.internal:5433/clinical_doc_db"
    sql = "CREATE TABLE t (id SERIAL PRIMARY KEY, ts TIMESTAMP WITH TIME ZONE)"
    assert mgr.adapt_query(sql) == sql


def test_mysql_url_configuration_and_dialect_adaptation():
    mgr = Database("mysql://clinical_user:secret@mysql.internal:3306/clinical_doc_db")
    assert mgr.engine_type == "mysql"
    assert mgr._mysql_params["host"] == "mysql.internal"
    assert mgr._mysql_params["port"] == 3306
    assert mgr._mysql_params["user"] == "clinical_user"
    assert mgr._mysql_params["password"] == "secret"
    assert mgr._mysql_params["database"] == "clinical_doc_db"

    adapted = mgr.adapt_query("CREATE TABLE t (id SERIAL PRIMARY KEY, ts TIMESTAMP WITH TIME ZONE)")
    assert "INT AUTO_INCREMENT PRIMARY KEY" in adapted
    assert "DATETIME" in adapted


def test_unsupported_database_scheme_raises():
    with pytest.raises(ValueError):
        Database("oracle://user:pass@host:1521/db")


def test_historical_after_negation_in_same_sentence():
    text = "Patient denies fever, denies cough, and has a history of hypertension."
    ents = negation_service.contextualize_entities(text, ner_service.extract_entities(text))
    by_name = {e["text"].lower(): e for e in ents}
    assert by_name["fever"]["is_negated"] is True
    assert by_name["cough"]["is_negated"] is True
    assert by_name["hypertension"]["is_negated"] is False
    assert by_name["hypertension"]["context_type"] == "historical"
