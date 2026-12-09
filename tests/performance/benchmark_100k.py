"""Performance benchmark on 100,000 production records (SRS §2.2 & §13.1)."""

from __future__ import annotations

import csv
import io
import time
import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import create_engine, delete, insert
from sqlalchemy.orm import Session

from src.analytics.production_analytics import analyze_production_period
from src.config.settings import settings
from src.database.connection import tenant_session
from src.database.models import (
    Organization,
    Product,
    ProductionLine,
    ProductionRecord,
    Shift,
)
from src.ingestion.column_mapping import (
    STANDARD_PRODUCTION_FIELDS,
    apply_column_mapping,
)
from src.ingestion.file_parser import parse_file
from src.ingestion.validation import validate_production_data

TARGET_ROWS = 100_000
BENCH_SLUG = "bench-100k"
VALIDATION_LIMIT_S = 10.0
DASHBOARD_LIMIT_S = 5.0


def _generate_synthetic_csv(num_rows: int) -> tuple[bytes, list[dict]]:
    """Generate a valid 100k-row CSV in memory and matching raw tuples for DB insert."""
    line_codes = [f"L{i}" for i in range(1, 5)]       # 4 lines
    product_codes = [f"P{i}" for i in range(1, 6)]    # 5 products
    shift_codes = [f"S{i}" for i in range(1, 4)]      # 3 shifts -> 60 combinations/day

    buf = io.StringIO()
    writer = csv.writer(buf)
    headers = list(STANDARD_PRODUCTION_FIELDS)
    writer.writerow(headers)

    base_date = date(2020, 1, 1)
    records_meta: list[dict] = []
    count = 0
    day_offset = 0

    while count < num_rows:
        prod_date = base_date + timedelta(days=day_offset)
        prod_date_str = prod_date.isoformat()
        for l_code in line_codes:
            for p_code in product_codes:
                for s_code in shift_codes:
                    if count >= num_rows:
                        break
                    writer.writerow([
                        prod_date_str,
                        l_code,
                        p_code,
                        "480.00",
                        "30.00",
                        "20.00",
                        "600",
                        "570",
                        "30",
                        "30.0000",
                        s_code,
                    ])
                    records_meta.append({
                        "production_date": prod_date,
                        "line_code": l_code,
                        "product_code": p_code,
                        "shift_code": s_code,
                    })
                    count += 1
                if count >= num_rows:
                    break
            if count >= num_rows:
                break
        day_offset += 1

    return buf.getvalue().encode("utf-8"), records_meta


def _cleanup_benchmark_org(engine) -> None:
    """Remove any leftover benchmark organization and its records."""
    with Session(engine) as session:
        org = session.query(Organization).filter_by(slug=BENCH_SLUG).first()
        if org is None:
            return
        session.execute(delete(ProductionRecord).where(ProductionRecord.organization_id == org.id))
        session.execute(delete(Shift).where(Shift.organization_id == org.id))
        session.execute(delete(Product).where(Product.organization_id == org.id))
        session.execute(delete(ProductionLine).where(ProductionLine.organization_id == org.id))
        session.execute(delete(Organization).where(Organization.id == org.id))
        session.commit()


def _extract_oee(analysis: object) -> str:
    """Safely format OEE regardless of dict or model return shape."""
    kpis = analysis.get("kpis", analysis) if isinstance(analysis, dict) else getattr(analysis, "kpis", analysis)
    oee = kpis.get("oee") if isinstance(kpis, dict) else getattr(kpis, "oee", None)
    return f"{oee:.2f}%" if oee is not None else "N/A"


def main() -> None:
    if settings.app_env == "production":
        raise RuntimeError("Refusing to run benchmark in production environment.")

    migrator_engine = create_engine(settings.migration_database_url)
    _cleanup_benchmark_org(migrator_engine)

    now = datetime.now(UTC)
    org_id = uuid.uuid4()
    line_ids: dict[str, uuid.UUID] = {}
    product_ids: dict[str, uuid.UUID] = {}
    shift_ids: dict[str, uuid.UUID] = {}

    try:
        with Session(migrator_engine) as session:
            org = Organization(
                id=org_id,
                name="Benchmark 100k Org",
                slug=BENCH_SLUG,
                timezone="UTC",
                status="active",
                created_at=now,
                updated_at=now,
            )
            session.add(org)
            session.flush()

            for i in range(1, 5):
                code = f"L{i}"
                lid = uuid.uuid4()
                line_ids[code] = lid
                session.add(ProductionLine(
                    id=lid, organization_id=org_id, code=code, name=f"Ligne {i}",
                    status="active", created_at=now,
                ))

            for i in range(1, 6):
                code = f"P{i}"
                pid = uuid.uuid4()
                product_ids[code] = pid
                session.add(Product(
                    id=pid, organization_id=org_id, code=code, name=f"Produit {i}",
                    unit_of_measure="unit", ideal_cycle_time_seconds=Decimal("30.0000"),
                    status="active", created_at=now,
                ))

            for i in range(1, 4):
                code = f"S{i}"
                sid = uuid.uuid4()
                shift_ids[code] = sid
                session.add(Shift(
                    id=sid, organization_id=org_id, code=code, name=f"Shift {i}",
                ))
            session.commit()

        print(f"Generating {TARGET_ROWS:,} synthetic production rows...")
        csv_bytes, records_meta = _generate_synthetic_csv(TARGET_ROWS)

        # --- BENCHMARK 1: Import Validation (< 10s) ---
        t0 = time.perf_counter()
        parsed = parse_file(csv_bytes, "benchmark_100k.csv")
        identity_mapping = {field: field for field in STANDARD_PRODUCTION_FIELDS}
        mapped_df = apply_column_mapping(parsed.dataframe, identity_mapping)
        report = validate_production_data(
            mapped_df,
            authorized_production_line_codes=set(line_ids.keys()),
            authorized_product_codes=set(product_ids.keys()),
        )
        t_validation = time.perf_counter() - t0
        error_count = len(getattr(report, "errors", []))

        # --- SETUP DB: Bulk insert 100k records ---
        print("Inserting 100,000 records into PostgreSQL for dashboard benchmark...")
        db_rows = [
            {
                "id": uuid.uuid4(),
                "organization_id": org_id,
                "import_batch_id": None,
                "production_line_id": line_ids[m["line_code"]],
                "product_id": product_ids[m["product_code"]],
                "shift_id": shift_ids[m["shift_code"]],
                "production_date": m["production_date"],
                "scheduled_time_minutes": Decimal("480.00"),
                "planned_downtime_minutes": Decimal("30.00"),
                "unplanned_downtime_minutes": Decimal("20.00"),
                "total_quantity": 600,
                "good_quantity": 570,
                "rejected_quantity": 30,
                "ideal_cycle_time_seconds": Decimal("30.0000"),
                "created_at": now,
            }
            for m in records_meta
        ]
        chunk_size = 10_000
        with Session(migrator_engine) as session:
            for start in range(0, len(db_rows), chunk_size):
                session.execute(insert(ProductionRecord), db_rows[start : start + chunk_size])
            session.commit()

        # --- BENCHMARK 2: Dashboard Analytics (< 5s) ---
        with tenant_session(org_id) as session:
            t1 = time.perf_counter()
            full_analysis = analyze_production_period(session)
            t_dashboard_full = time.perf_counter() - t1

            t2 = time.perf_counter()
            filtered_analysis = analyze_production_period(
                session,
                start_date=date(2022, 1, 1),
                end_date=date(2022, 3, 31),
                production_line_id=line_ids["L1"],
            )
            t_dashboard_filtered = time.perf_counter() - t2

        print("\n=== IIH 100k PERFORMANCE BENCHMARK (SRS §2.2 & §13.1) ===")
        v_status = "PASS" if t_validation <= VALIDATION_LIMIT_S and error_count == 0 else "FAIL"
        d_full_status = "PASS" if t_dashboard_full <= DASHBOARD_LIMIT_S else "FAIL"
        d_filt_status = "PASS" if t_dashboard_filtered <= DASHBOARD_LIMIT_S else "FAIL"

        print(f"1. Validation 100k rows : {t_validation:.3f}s (target < {VALIDATION_LIMIT_S:.1f}s, errors={error_count}) -> {v_status}")
        print(f"2a. Dashboard full 100k : {t_dashboard_full:.3f}s (target < {DASHBOARD_LIMIT_S:.1f}s, OEE={_extract_oee(full_analysis)}) -> {d_full_status}")
        print(f"2b. Dashboard filtered  : {t_dashboard_filtered:.3f}s (target < {DASHBOARD_LIMIT_S:.1f}s, OEE={_extract_oee(filtered_analysis)}) -> {d_filt_status}")

    finally:
        print("\nCleaning up benchmark data...")
        _cleanup_benchmark_org(migrator_engine)
        migrator_engine.dispose()
        print("Cleanup complete.")


if __name__ == "__main__":
    main()