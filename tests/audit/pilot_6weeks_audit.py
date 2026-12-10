"""6-week pilot functional and business audit for IIH V1 (without modifying prod data)."""

from __future__ import annotations

import io
import tempfile
import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import openpyxl
from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import Session

from src.analytics.production_analytics import analyze_production_period
from src.auth.authentication import authenticate_development_user
from src.config.settings import settings
from src.database.connection import tenant_session
from src.database.models import (
    DowntimeEvent,
    ImportBatch,
    ImportError,
    Membership,
    Organization,
    Product,
    ProductionLine,
    ProductionRecord,
    QualityRecord,
    Shift,
    User,
)
from src.database.repositories.production_repository import (
    get_downtime_events,
    get_production_records,
    get_quality_records,
)
from src.ingestion.column_mapping import STANDARD_PRODUCTION_FIELDS
from src.ingestion.import_service import import_production_file
from src.reporting.excel_export import export_production_excel
from src.reporting.pdf_export import export_production_pdf

AUDIT_ORG_SLUG = "audit-6weeks"
AUDIT_USER_EMAIL = "audit.pilot@iih.local"
TOLERANCE = 1e-6


def _extract_kpis(analysis: object) -> dict[str, float | None]:
    kpis = analysis.get("kpis", analysis) if isinstance(analysis, dict) else getattr(analysis, "kpis", analysis)
    keys = ("availability", "performance", "quality_rate", "oee")
    if isinstance(kpis, dict):
        return {k: kpis.get(k) for k in keys}
    return {k: getattr(kpis, k, None) for k in keys}


def _independent_oee(rows: list[dict]) -> dict[str, float | None]:
    """Independent OEE/TRS calculation directly from raw sums (outside src/kpi_engine)."""
    if not rows:
        return {"availability": None, "performance": None, "quality_rate": None, "oee": None}

    sum_planned = sum(r["scheduled_time_minutes"] - r["planned_downtime_minutes"] for r in rows)
    sum_operating = sum(
        (r["scheduled_time_minutes"] - r["planned_downtime_minutes"]) - r["unplanned_downtime_minutes"]
        for r in rows
    )
    sum_ideal = sum((r["ideal_cycle_time_seconds"] * r["total_quantity"]) / 60.0 for r in rows)
    sum_total_qty = sum(r["total_quantity"] for r in rows)
    sum_good_qty = sum(r["good_quantity"] for r in rows)

    availability = (sum_operating / sum_planned) * 100.0 if sum_planned > 0 else None
    performance = (sum_ideal / sum_operating) * 100.0 if sum_operating > 0 else None
    quality_rate = (sum_good_qty / sum_total_qty) * 100.0 if sum_total_qty > 0 else None

    if availability is not None and performance is not None and quality_rate is not None:
        oee = (availability / 100.0) * (performance / 100.0) * (quality_rate / 100.0) * 100.0
    else:
        oee = None

    return {
        "availability": availability,
        "performance": performance,
        "quality_rate": quality_rate,
        "oee": oee,
    }


def _assert_close(label: str, expected: dict[str, float | None], actual: dict[str, float | None]) -> None:
    for metric in ("availability", "performance", "quality_rate", "oee"):
        exp_val = expected[metric]
        act_val = actual[metric]
        if exp_val is None or act_val is None:
            assert exp_val is None and act_val is None, f"{label} {metric}: expected {exp_val}, got {act_val}"
        else:
            diff = abs(float(exp_val) - float(act_val))
            assert diff <= TOLERANCE, f"{label} {metric}: expected {exp_val:.8f}, got {act_val:.8f} (diff={diff})"


def _build_6week_pilot_xlsx() -> tuple[bytes, list[dict]]:
    """Build a realistic 6-week (42 days x 3 lines x 2 shifts = 252 rows) XLSX workbook."""
    start_day = date(2026, 1, 5)  # Monday, Week 1
    lines = ["L1", "L2", "L3"]
    products = [
        ("P1", 24.0),
        ("P2", 30.0),
        ("P3", 36.0),
    ]
    shifts = ["MATIN", "APRES_MIDI"]

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Production_6Weeks"
    headers = list(STANDARD_PRODUCTION_FIELDS)
    ws.append(headers)

    raw_rows: list[dict] = []
    for day_idx in range(42):
        prod_date = start_day + timedelta(days=day_idx)
        week_num = (day_idx // 7) + 1
        for l_idx, line_code in enumerate(lines):
            for s_idx, shift_code in enumerate(shifts):
                prod_code, cycle_sec = products[(day_idx + l_idx + s_idx) % len(products)]
                scheduled = 480.0 if s_idx == 0 else 450.0
                planned_dt = 30.0 if day_idx % 3 == 0 else 0.0
                unplanned_dt = float((day_idx * 7 + l_idx * 11 + s_idx * 5) % 55)
                total_qty = 500 + ((day_idx * 13 + l_idx * 29 + s_idx * 17) % 250)
                rejected_qty = 5 + ((day_idx + l_idx * 3 + s_idx) % 25)
                good_qty = total_qty - rejected_qty

                row_dict = {
                    "week": week_num,
                    "production_date": prod_date,
                    "production_line_code": line_code,
                    "product_code": prod_code,
                    "scheduled_time_minutes": scheduled,
                    "planned_downtime_minutes": planned_dt,
                    "unplanned_downtime_minutes": unplanned_dt,
                    "total_quantity": total_qty,
                    "good_quantity": good_qty,
                    "rejected_quantity": rejected_qty,
                    "ideal_cycle_time_seconds": cycle_sec,
                    "shift_code": shift_code,
                }
                raw_rows.append(row_dict)
                ws.append([
                    prod_date.isoformat(),
                    line_code,
                    prod_code,
                    scheduled,
                    planned_dt,
                    unplanned_dt,
                    total_qty,
                    good_qty,
                    rejected_qty,
                    cycle_sec,
                    shift_code,
                ])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue(), raw_rows


def _cleanup_audit_entities(engine) -> None:
    with Session(engine) as session:
        org = session.query(Organization).filter_by(slug=AUDIT_ORG_SLUG).first()
        if org is not None:
            batch_ids = list(
                session.scalars(select(ImportBatch.id).where(ImportBatch.organization_id == org.id))
            )
            if batch_ids:
                session.execute(delete(ImportError).where(ImportError.import_batch_id.in_(batch_ids)))
            session.execute(delete(QualityRecord).where(QualityRecord.organization_id == org.id))
            session.execute(delete(DowntimeEvent).where(DowntimeEvent.organization_id == org.id))
            session.execute(delete(ProductionRecord).where(ProductionRecord.organization_id == org.id))
            session.execute(delete(ImportBatch).where(ImportBatch.organization_id == org.id))
            session.execute(delete(Shift).where(Shift.organization_id == org.id))
            session.execute(delete(Product).where(Product.organization_id == org.id))
            session.execute(delete(ProductionLine).where(ProductionLine.organization_id == org.id))
            session.execute(delete(Membership).where(Membership.organization_id == org.id))
            session.execute(delete(Organization).where(Organization.id == org.id))

        user = session.query(User).filter_by(email=AUDIT_USER_EMAIL).first()
        if user is not None:
            session.execute(delete(Membership).where(Membership.user_id == user.id))
            session.execute(delete(User).where(User.id == user.id))
        session.commit()


def main() -> None:
    if settings.app_env == "production":
        raise RuntimeError("Audit script cannot run in production environment.")

    migrator_engine = create_engine(settings.migration_database_url)
    _cleanup_audit_entities(migrator_engine)

    now = datetime.now(UTC)
    org_id = uuid.uuid4()
    user_id = uuid.uuid4()
    line_ids: dict[str, uuid.UUID] = {}

    try:
        # 1. Setup isolated test organization, admin user, lines, products, shifts
        with Session(migrator_engine) as session:
            session.add(Organization(
                id=org_id, name="Audit Pilote 6 Semaines", slug=AUDIT_ORG_SLUG,
                industry_type="Automotive", country="Morocco", timezone="UTC",
                status="active", created_at=now, updated_at=now,
            ))
            session.add(User(
                id=user_id, email=AUDIT_USER_EMAIL, full_name="Auditeur Pilote",
                status="active", created_at=now,
            ))
            session.flush()
            session.add(Membership(
                id=uuid.uuid4(), organization_id=org_id, user_id=user_id,
                role="org_admin", status="active", created_at=now,
            ))

            for code in ("L1", "L2", "L3"):
                lid = uuid.uuid4()
                line_ids[code] = lid
                session.add(ProductionLine(
                    id=lid, organization_id=org_id, code=code, name=f"Ligne {code}",
                    status="active", created_at=now,
                ))

            for code, cycle in (("P1", "24.0000"), ("P2", "30.0000"), ("P3", "36.0000")):
                session.add(Product(
                    id=uuid.uuid4(), organization_id=org_id, code=code, name=f"Produit {code}",
                    unit_of_measure="unit", ideal_cycle_time_seconds=Decimal(cycle),
                    status="active", created_at=now,
                ))

            for code in ("MATIN", "APRES_MIDI"):
                session.add(Shift(
                    id=uuid.uuid4(), organization_id=org_id, code=code, name=f"Équipe {code}",
                ))
            session.commit()

        # 2. Generate 6-week Excel and import via real import_production_file
        xlsx_bytes, raw_rows = _build_6week_pilot_xlsx()
        mapping = {f: f for f in STANDARD_PRODUCTION_FIELDS}
        import_result = import_production_file(
            organization_id=org_id,
            uploaded_by=user_id,
            filename="pilot_6weeks.xlsx",
            file_bytes=xlsx_bytes,
            mapping=mapping,
            allow_partial=False,
        )
        assert import_result.status == "completed", f"Import failed: {import_result}"
        assert import_result.accepted_rows == 252, f"Expected 252 accepted, got {import_result.accepted_rows}"
        assert import_result.rejected_rows == 0, f"Expected 0 rejected, got {import_result.rejected_rows}"
        print(f"[PASS] Import 6 semaines XLSX : {import_result.accepted_rows} lignes insérées (batch={import_result.batch_id})")

        # 3. Seed corresponding downtime_events & quality_records inside tenant_session
        downtime_cats = ["Mechanical Failure", "Changeover", "Material Shortage", "Electrical Failure"]
        defect_types = ["Dimensional Defect", "Surface Scratch", "Assembly Error"]
        with tenant_session(org_id) as session:
            db_records = get_production_records(session)
            assert len(db_records) == 252, f"Expected 252 DB records, got {len(db_records)}"

            for idx, rec in enumerate(db_records):
                if float(rec.unplanned_downtime_minutes) > 0:
                    start_dt = datetime.combine(rec.production_date, datetime.min.time(), tzinfo=UTC)
                    dur = Decimal(str(rec.unplanned_downtime_minutes))
                    session.add(DowntimeEvent(
                        id=uuid.uuid4(),
                        organization_id=org_id,
                        production_record_id=rec.id,
                        downtime_category=downtime_cats[idx % len(downtime_cats)],
                        is_planned=False,
                        start_time=start_dt,
                        end_time=start_dt + timedelta(minutes=float(dur)),
                        duration_minutes=dur,
                        description="Arrêt pilote 6 semaines",
                        created_at=now,
                    ))
                if rec.rejected_quantity > 0:
                    session.add(QualityRecord(
                        id=uuid.uuid4(),
                        organization_id=org_id,
                        production_record_id=rec.id,
                        defect_type=defect_types[idx % len(defect_types)],
                        defect_quantity=rec.rejected_quantity,
                        inspection_date=rec.production_date,
                        description="Défaut pilote 6 semaines",
                    ))

        # 4. Independent OEE/TRS verification (global, by week, by line) within 1e-6
        with tenant_session(org_id) as session:
            # Global
            global_app = _extract_kpis(analyze_production_period(session))
            global_ind = _independent_oee(raw_rows)
            _assert_close("Global 6 semaines", global_ind, global_app)
            print(
                f"[PASS] Recalcul indépendant Global : Dispo={global_ind['availability']:.4f}%, "
                f"Perf={global_ind['performance']:.4f}%, Qual={global_ind['quality_rate']:.4f}%, "
                f"TRS={global_ind['oee']:.4f}% (écart <= {TOLERANCE})"
            )

            # By week (6 weeks)
            start_day = date(2026, 1, 5)
            for w in range(1, 7):
                w_start = start_day + timedelta(days=(w - 1) * 7)
                w_end = w_start + timedelta(days=6)
                w_rows = [r for r in raw_rows if r["week"] == w]
                w_app = _extract_kpis(analyze_production_period(session, start_date=w_start, end_date=w_end))
                w_ind = _independent_oee(w_rows)
                _assert_close(f"Semaine {w}", w_ind, w_app)
            print("[PASS] Agrégation par semaine (S1..S6) : écart <= 1e-6 sur les 6 semaines")

            # By line (L1, L2, L3)
            for code, lid in line_ids.items():
                l_rows = [r for r in raw_rows if r["production_line_code"] == code]
                l_app = _extract_kpis(analyze_production_period(session, production_line_id=lid))
                l_ind = _independent_oee(l_rows)
                _assert_close(f"Ligne {code}", l_ind, l_app)
            print("[PASS] Agrégation par ligne (L1..L3) : écart <= 1e-6 sur les 3 lignes")

            downtimes = get_downtime_events(session)
            qualities = get_quality_records(session)
            assert len(downtimes) > 0 and len(qualities) == 252
            print(f"[PASS] Données arrêts ({len(downtimes)}) et qualité ({len(qualities)}) vérifiées via tenant_session")

        # 5. Generate and inspect Excel & PDF reports via real auth context
        user_ctx = authenticate_development_user(AUDIT_USER_EMAIL, AUDIT_ORG_SLUG)
        excel_bytes = export_production_excel(user_ctx)
        pdf_bytes = export_production_pdf(user_ctx)

        with tempfile.TemporaryDirectory() as tmpdir:
            xlsx_path = Path(tmpdir) / "rapport_pilote_6semaines.xlsx"
            pdf_path = Path(tmpdir) / "rapport_pilote_6semaines.pdf"
            xlsx_path.write_bytes(excel_bytes)
            pdf_path.write_bytes(pdf_bytes)

            assert xlsx_path.exists() and xlsx_path.stat().st_size > 0
            assert pdf_path.exists() and pdf_path.stat().st_size > 0
            assert pdf_bytes.startswith(b"%PDF-") and b"%%EOF" in pdf_bytes[-1024:]

            wb_out = openpyxl.load_workbook(xlsx_path)
            expected_sheets = ["Summary", "Production Records", "Downtime Analysis", "Quality Records", "KPI Definitions"]
            assert wb_out.sheetnames == expected_sheets, f"Unexpected sheets: {wb_out.sheetnames}"
            prod_sheet_rows = wb_out["Production Records"].max_row
            assert prod_sheet_rows >= 253, f"Expected header + 252 rows, got {prod_sheet_rows}"
            summary_text = " ".join(
                str(cell.value)
                for row in wb_out["Summary"].iter_rows()
                for cell in row
                if cell.value is not None
            )
            assert "Audit Pilote 6 Semaines" in summary_text
            print(
                f"[PASS] Rapports Excel ({xlsx_path.stat().st_size} octets, 5 onglets, {prod_sheet_rows - 1} lignes) "
                f"et PDF ({pdf_path.stat().st_size} octets, en-tête %PDF- et %%EOF valides)"
            )

    finally:
        _cleanup_audit_entities(migrator_engine)
        migrator_engine.dispose()
        print("[PASS] Nettoyage complet de l'organisation d'audit (données existantes intactes).")


if __name__ == "__main__":
    main()