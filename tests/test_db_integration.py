"""PostgreSQL integration tests. Skipped if DATABASE_URL is not set/unreachable."""

from __future__ import annotations

import os
from datetime import date

import pytest
from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

load_dotenv()


def _db_available() -> bool:
    url = os.getenv("DATABASE_URL")
    if not url:
        return False
    try:
        from poweriq.storage.db import get_engine

        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _db_available(), reason="PostgreSQL DATABASE_URL not set or unreachable")


def test_db_connectivity():
    from poweriq.storage.db import get_engine
    from sqlalchemy import text

    engine = get_engine()
    with engine.connect() as conn:
        assert conn.execute(text("SELECT 1")).scalar() == 1


def test_transaction_rollback():
    from poweriq.storage.db import SessionLocal, get_engine
    from poweriq.storage.models import DataSource

    s = SessionLocal(bind=get_engine())
    try:
        ds = DataSource(name="__pytest_rollback_ds__", source_type="test", base_url=None, notes="tmp")
        s.add(ds)
        s.flush()
        s.rollback()
        cnt = s.query(DataSource).filter_by(name="__pytest_rollback_ds__").count()
        assert cnt == 0
    finally:
        s.close()


def test_unique_constraint_electricity_observation_non_null_district():
    # This test documents behavior; for NULL district_id, Postgres default unique allows multiples.
    # We test with a non-null district case by creating a temp district.
    from poweriq.storage.db import SessionLocal, get_engine
    from poweriq.storage.models import DataSource, District, ElectricityObservation

    s = SessionLocal(bind=get_engine())
    try:
        ds = s.query(DataSource).filter_by(name="__pytest_elec_ds2__").first()
        if ds is None:
            ds = DataSource(name="__pytest_elec_ds2__", source_type="test", base_url=None, notes="test")
            s.add(ds)
            s.commit()
        dist = s.query(District).filter_by(slug="__pytest_dist__").first()
        if dist is None:
            dist = District(slug="__pytest_dist__", name="Test District")
            s.add(dist)
            s.commit()
        # cleanup any existing
        s.query(ElectricityObservation).filter(
            ElectricityObservation.data_source_id == ds.id,
            ElectricityObservation.observation_date == date(2099, 1, 3),
            ElectricityObservation.metric_name == "__pytest_metric2__",
        ).delete(synchronize_session=False)
        s.commit()
        eo1 = ElectricityObservation(
            data_source_id=ds.id,
            observation_date=date(2099, 1, 3),
            geography_level="district",
            district_id=dist.id,
            metric_name="__pytest_metric2__",
            value=1.0,
            unit="MU",
        )
        s.add(eo1)
        s.commit()
        eo2 = ElectricityObservation(
            data_source_id=ds.id,
            observation_date=date(2099, 1, 3),
            geography_level="district",
            district_id=dist.id,
            metric_name="__pytest_metric2__",
            value=2.0,
            unit="MU",
        )
        s.add(eo2)
        with pytest.raises(IntegrityError):
            s.commit()
        s.rollback()
    finally:
        try:
            s.query(ElectricityObservation).filter(ElectricityObservation.data_source_id == ds.id).delete(synchronize_session=False)
            s.query(District).filter(District.slug == "__pytest_dist__").delete(synchronize_session=False)
            s.query(DataSource).filter(DataSource.name == "__pytest_elec_ds2__").delete(synchronize_session=False)
            s.commit()
        except Exception:
            s.rollback()
        s.close()


def test_foreign_key_constraint_electricity_observation():
    from poweriq.storage.db import SessionLocal, get_engine
    from poweriq.storage.models import ElectricityObservation

    s = SessionLocal(bind=get_engine())
    try:
        eo = ElectricityObservation(
            data_source_id=999999999,  # non-existent
            observation_date=date(2099, 1, 2),
            geography_level="state",
            district_id=None,
            metric_name="__pytest_fk_test__",
            value=1.0,
            unit="MU",
        )
        s.add(eo)
        with pytest.raises(IntegrityError):
            s.commit()
        s.rollback()
    finally:
        s.close()


def test_tgslc_idempotent_reingest_small_range():
    from poweriq.storage.db import SessionLocal, get_engine
    from poweriq.storage.ingest_tgsldc import ingest_tgsldc_range
    from poweriq.storage.models import ElectricityObservation

    s = SessionLocal(bind=get_engine())
    try:
        res = ingest_tgsldc_range(s, "2026-12-01", "2026-12-05")
        assert res["status"] in ("success", "partial")
        after = s.query(ElectricityObservation).count()
        res2 = ingest_tgsldc_range(s, "2026-12-01", "2026-12-05")
        assert res2["accepted_inserts_attempted"] == 0
        after2 = s.query(ElectricityObservation).count()
        assert after2 == after
    finally:
        s.close()


def test_openmeteo_idempotent_reingest_hyderabad():
    from poweriq.storage.db import SessionLocal, get_engine
    from poweriq.storage.ingest_open_meteo import ingest_open_meteo_hyderabad
    from poweriq.storage.models import WeatherObservation

    s = SessionLocal(bind=get_engine())
    try:
        res = ingest_open_meteo_hyderabad(s, "2025-12-01", "2025-12-02")
        assert res["status"] == "success"
        after = s.query(WeatherObservation).count()
        res2 = ingest_open_meteo_hyderabad(s, "2025-12-01", "2025-12-02")
        assert res2["inserted"] == 0
        after2 = s.query(WeatherObservation).count()
        assert after2 == after
    finally:
        s.close()
