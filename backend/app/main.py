from __future__ import annotations

import json
import re
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.ai_assistant import generate_assistant_reply
from app.config import REPORTS_DIR, get_settings
from app.database import Base, SessionLocal, engine, get_db
from app.models import (
    ChatMessage,
    Deduction,
    IncomeDetail,
    TaxCalculation,
    TaxReport,
    User,
    UserProfile,
)
from app.pdf_report import generate_tax_pdf
from app.schemas import (
    AuthResponse,
    ChatRequest,
    LoginRequest,
    ProfileResponse,
    ProfileUpdate,
    RegisterRequest,
    ReportGenerateRequest,
    TaxCalculateRequest,
    TaxDataSaveRequest,
    UserSummary,
)
from app.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.seed import seed_demo_data
from app.tax_engine import calculate_tax_comparison, load_tax_rules

settings = get_settings()

INCOME_FIELDS = [
    "annual_salary",
    "basic_salary",
    "dearness_allowance",
    "hra_received",
    "rent_paid",
    "is_metro",
    "other_allowances",
    "employer_nps",
    "employer_epf",
    "professional_tax",
    "business_income",
    "rental_income",
    "municipal_taxes_paid",
    "home_loan_interest_let_out",
    "home_loan_interest_self_occupied",
    "interest_income_savings",
    "interest_income_fd",
    "other_income",
]

DEDUCTION_FIELDS = [
    "sec_80c_epf_ppf",
    "sec_80c_elss",
    "sec_80c_lic",
    "sec_80c_home_principal",
    "sec_80c_others",
    "sec_80ccd_1b_nps",
    "sec_80d_self_family",
    "sec_80d_self_senior",
    "sec_80d_parents",
    "sec_80d_parents_senior",
    "sec_80d_preventive",
    "sec_80e_education_interest",
    "sec_80g_100_no_limit",
    "sec_80g_50_no_limit",
    "sec_80g_100_with_limit",
    "sec_80g_50_with_limit",
    "other_chapter_via_old",
]


_db_initialized = False


def ensure_initialized() -> None:
    """Create tables and seed demo user once per process (serverless-safe)."""
    global _db_initialized
    if _db_initialized:
        return
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_demo_data(db)
    finally:
        db.close()
    _db_initialized = True


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_initialized()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="Intelligent Indian Income Tax Calculator, Regime Comparator, Optimizer & AI Assistant API.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    if isinstance(exc, HTTPException):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected server error occurred. Please try again."},
    )


# ---------- Helpers ----------

def _get_or_create_profile(db: Session, user: User) -> UserProfile:
    if user.profile is not None:
        return user.profile
    profile = UserProfile(user_id=user.id, financial_year=settings.DEFAULT_FINANCIAL_YEAR)
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


def _get_income_dict(db: Session, user_id: int, financial_year: str) -> dict[str, Any]:
    row = db.scalar(
        select(IncomeDetail).where(
            IncomeDetail.user_id == user_id, IncomeDetail.financial_year == financial_year
        )
    )
    if not row:
        return {k: (True if k == "is_metro" else 0.0) for k in INCOME_FIELDS}
    return {k: getattr(row, k) for k in INCOME_FIELDS}


def _get_deduction_dict(db: Session, user_id: int, financial_year: str) -> dict[str, Any]:
    row = db.scalar(
        select(Deduction).where(
            Deduction.user_id == user_id, Deduction.financial_year == financial_year
        )
    )
    if not row:
        return {k: (False if k.endswith("_senior") else 0.0) for k in DEDUCTION_FIELDS}
    return {k: getattr(row, k) for k in DEDUCTION_FIELDS}


def _upsert_income_and_deductions(
    db: Session,
    user_id: int,
    financial_year: str,
    income_data: dict[str, Any],
    deduction_data: dict[str, Any],
) -> None:
    inc = db.scalar(
        select(IncomeDetail).where(
            IncomeDetail.user_id == user_id, IncomeDetail.financial_year == financial_year
        )
    )
    if not inc:
        inc = IncomeDetail(user_id=user_id, financial_year=financial_year)
        db.add(inc)
    for k in INCOME_FIELDS:
        if k in income_data:
            setattr(inc, k, income_data[k])

    ded = db.scalar(
        select(Deduction).where(
            Deduction.user_id == user_id, Deduction.financial_year == financial_year
        )
    )
    if not ded:
        ded = Deduction(user_id=user_id, financial_year=financial_year)
        db.add(ded)
    for k in DEDUCTION_FIELDS:
        if k in deduction_data:
            setattr(ded, k, deduction_data[k])
    db.commit()


def _compute_for_user(db: Session, user: User, financial_year: str | None = None) -> tuple[dict[str, Any], UserProfile]:
    profile = _get_or_create_profile(db, user)
    fy = financial_year or profile.financial_year or settings.DEFAULT_FINANCIAL_YEAR
    inc = _get_income_dict(db, user.id, fy)
    ded = _get_deduction_dict(db, user.id, fy)
    result = calculate_tax_comparison(
        financial_year=fy,
        age=profile.age,
        residential_status=profile.residential_status,
        employment_type=profile.employment_type,
        city=profile.city,
        income=inc,
        deductions=ded,
        selected_regime=profile.preferred_regime,
    )
    return result, profile


# ---------- Health & Rules ----------

@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "default_fy": settings.DEFAULT_FINANCIAL_YEAR,
        "ai_provider": settings.active_ai_provider,
    }


@app.get("/api/tax/rules")
def get_tax_rules() -> dict[str, Any]:
    return load_tax_rules()


# ---------- Authentication ----------

@app.post("/api/auth/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> AuthResponse:
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Please log in instead.",
        )
    user = User(
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    db.flush()

    profile = UserProfile(
        user_id=user.id,
        city=payload.city or "Bengaluru",
        employment_type=payload.employment_type,
        financial_year=settings.DEFAULT_FINANCIAL_YEAR,
    )
    db.add(profile)
    db.add(
        ChatMessage(
            user_id=user.id,
            role="assistant",
            provider="builtin",
            content=(
                f"Welcome, **{user.full_name.split()[0]}**! I'm **TaxPilot AI**, your Indian income tax assistant. "
                "Start by entering your salary and deductions in the **Income Tax Calculator**, then ask me which regime saves you more!"
            ),
        )
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email)
    return AuthResponse(
        access_token=token,
        user=UserSummary(id=user.id, full_name=user.full_name, email=user.email, created_at=user.created_at),
    )


@app.post("/api/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    user = db.scalar(select(User).where(User.email == payload.email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated.",
        )
    token = create_access_token(user.id, user.email)
    return AuthResponse(
        access_token=token,
        user=UserSummary(id=user.id, full_name=user.full_name, email=user.email, created_at=user.created_at),
    )


@app.get("/api/auth/me", response_model=UserSummary)
def get_me(current_user: User = Depends(get_current_user)) -> UserSummary:
    return UserSummary(
        id=current_user.id,
        full_name=current_user.full_name,
        email=current_user.email,
        created_at=current_user.created_at,
    )


# ---------- Profile & Settings ----------

@app.get("/api/profile", response_model=ProfileResponse)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    profile = _get_or_create_profile(db, current_user)
    return ProfileResponse(
        full_name=current_user.full_name,
        email=current_user.email,
        age=profile.age,
        residential_status=profile.residential_status,
        employment_type=profile.employment_type,
        city=profile.city,
        financial_year=profile.financial_year,
        preferred_regime=profile.preferred_regime,
        pan_masked=profile.pan_masked,
        phone=profile.phone,
        theme=profile.theme,
        email_reminders=profile.email_reminders,
        auto_save_calcs=profile.auto_save_calcs,
        updated_at=profile.updated_at,
    )


@app.put("/api/profile", response_model=ProfileResponse)
def update_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    profile = _get_or_create_profile(db, current_user)
    if payload.full_name:
        current_user.full_name = " ".join(payload.full_name.strip().split())
    profile.age = payload.age
    profile.residential_status = payload.residential_status
    profile.employment_type = payload.employment_type
    profile.city = payload.city
    profile.financial_year = payload.financial_year
    profile.preferred_regime = payload.preferred_regime
    profile.pan_masked = payload.pan_masked
    profile.phone = payload.phone
    profile.theme = payload.theme
    profile.email_reminders = payload.email_reminders
    profile.auto_save_calcs = payload.auto_save_calcs
    db.commit()
    db.refresh(profile)
    db.refresh(current_user)
    return ProfileResponse(
        full_name=current_user.full_name,
        email=current_user.email,
        age=profile.age,
        residential_status=profile.residential_status,
        employment_type=profile.employment_type,
        city=profile.city,
        financial_year=profile.financial_year,
        preferred_regime=profile.preferred_regime,
        pan_masked=profile.pan_masked,
        phone=profile.phone,
        theme=profile.theme,
        email_reminders=profile.email_reminders,
        auto_save_calcs=profile.auto_save_calcs,
        updated_at=profile.updated_at,
    )


# ---------- Tax Data & Calculator ----------

@app.get("/api/tax/data")
def get_tax_data(
    financial_year: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    profile = _get_or_create_profile(db, current_user)
    fy = financial_year or profile.financial_year
    return {
        "financial_year": fy,
        "income": _get_income_dict(db, current_user.id, fy),
        "deductions": _get_deduction_dict(db, current_user.id, fy),
        "profile": {
            "age": profile.age,
            "residential_status": profile.residential_status,
            "employment_type": profile.employment_type,
            "city": profile.city,
            "preferred_regime": profile.preferred_regime,
        },
    }


@app.put("/api/tax/data")
def save_tax_data(
    payload: TaxDataSaveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _upsert_income_and_deductions(
        db,
        current_user.id,
        payload.financial_year,
        payload.income.model_dump(),
        payload.deductions.model_dump(),
    )
    result, _ = _compute_for_user(db, current_user, payload.financial_year)
    return {"status": "saved", "calculation": result}


@app.post("/api/tax/calculate")
def calculate_tax(
    payload: TaxCalculateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    inc_dict = payload.income.model_dump()
    ded_dict = payload.deductions.model_dump()

    result = calculate_tax_comparison(
        financial_year=payload.financial_year,
        age=payload.age,
        residential_status=payload.residential_status,
        employment_type=payload.employment_type,
        city=payload.city,
        income=inc_dict,
        deductions=ded_dict,
        selected_regime=payload.selected_regime,
    )

    if payload.save_inputs:
        _upsert_income_and_deductions(db, current_user.id, payload.financial_year, inc_dict, ded_dict)
        profile = _get_or_create_profile(db, current_user)
        profile.financial_year = payload.financial_year
        profile.age = payload.age
        profile.city = payload.city
        profile.employment_type = payload.employment_type
        profile.residential_status = payload.residential_status
        db.commit()

    calc_id = None
    if payload.save_to_history:
        calc = TaxCalculation(
            user_id=current_user.id,
            financial_year=result["financial_year"],
            assessment_year=result["assessment_year"],
            regime_selected=result["selected_regime"],
            gross_total_income=result["old_regime"]["gross_total_unadjusted"],
            old_taxable_income=result["old_regime"]["taxable_income"],
            old_total_tax=result["old_regime"]["total_tax"],
            new_taxable_income=result["new_regime"]["taxable_income"],
            new_total_tax=result["new_regime"]["total_tax"],
            recommended_regime=result["recommended_regime"],
            estimated_savings=result["estimated_savings"],
            result_json=json.dumps(result),
        )
        db.add(calc)
        db.commit()
        db.refresh(calc)
        calc_id = calc.id

    return {"calculation_id": calc_id, "result": result}


@app.post("/api/tax/calculate-public")
def calculate_tax_public(payload: TaxCalculateRequest) -> dict[str, Any]:
    """Stateless quick estimate endpoint without authentication (never persists)."""
    result = calculate_tax_comparison(
        financial_year=payload.financial_year,
        age=payload.age,
        residential_status=payload.residential_status,
        employment_type=payload.employment_type,
        city=payload.city,
        income=payload.income.model_dump(),
        deductions=payload.deductions.model_dump(),
        selected_regime=payload.selected_regime,
    )
    return {"result": result}


@app.get("/api/tax/calculations")
def list_calculations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(TaxCalculation)
        .where(TaxCalculation.user_id == current_user.id)
        .order_by(desc(TaxCalculation.created_at))
        .limit(25)
    ).all()
    return [
        {
            "id": r.id,
            "financial_year": r.financial_year,
            "assessment_year": r.assessment_year,
            "regime_selected": r.regime_selected,
            "gross_total_income": r.gross_total_income,
            "old_taxable_income": r.old_taxable_income,
            "old_total_tax": r.old_total_tax,
            "new_taxable_income": r.new_taxable_income,
            "new_total_tax": r.new_total_tax,
            "recommended_regime": r.recommended_regime,
            "estimated_savings": r.estimated_savings,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@app.delete("/api/tax/calculations/{calc_id}")
def delete_calculation(
    calc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    row = db.scalar(
        select(TaxCalculation).where(
            TaxCalculation.id == calc_id, TaxCalculation.user_id == current_user.id
        )
    )
    if not row:
        raise HTTPException(status_code=404, detail="Calculation not found.")
    db.delete(row)
    db.commit()
    return {"status": "deleted"}


# ---------- Dashboard & Optimization ----------

@app.get("/api/dashboard")
def get_dashboard(
    financial_year: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    result, profile = _compute_for_user(db, current_user, financial_year)
    chosen_key = result["selected_regime"]
    chosen = result["new_regime"] if chosen_key == "new" else result["old_regime"]

    recent_calcs = db.scalars(
        select(TaxCalculation)
        .where(TaxCalculation.user_id == current_user.id)
        .order_by(desc(TaxCalculation.created_at))
        .limit(5)
    ).all()
    report_count = len(
        db.scalars(select(TaxReport.id).where(TaxReport.user_id == current_user.id)).all()
    )

    potential_extra_savings = sum(
        float(r.get("estimated_tax_saving") or 0)
        for r in result["recommendations"]
        if r.get("regime_applicability") == "both" or chosen_key == "old"
    )

    return {
        "user": {"full_name": current_user.full_name, "email": current_user.email},
        "profile": {
            "age": profile.age,
            "city": profile.city,
            "employment_type": profile.employment_type,
            "financial_year": result["financial_year"],
            "preferred_regime": profile.preferred_regime,
        },
        "kpis": {
            "annual_income": result["old_regime"]["gross_total_unadjusted"],
            "estimated_tax_liability": chosen["total_tax"],
            "estimated_tax_savings": result["estimated_savings"],
            "potential_extra_savings": round(potential_extra_savings, 0),
            "selected_regime": chosen_key,
            "recommended_regime": result["recommended_regime"],
            "effective_tax_rate": chosen["effective_tax_rate"],
            "monthly_tds": chosen["monthly_tax"],
            "total_deductions_claimed": chosen["total_exemptions_and_deductions"],
            "reports_count": report_count,
        },
        "calculation": result,
        "recent_calculations": [
            {
                "id": c.id,
                "financial_year": c.financial_year,
                "gross_total_income": c.gross_total_income,
                "old_total_tax": c.old_total_tax,
                "new_total_tax": c.new_total_tax,
                "recommended_regime": c.recommended_regime,
                "estimated_savings": c.estimated_savings,
                "created_at": c.created_at.isoformat(),
            }
            for c in recent_calcs
        ],
    }


@app.get("/api/optimization")
def get_optimization(
    financial_year: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    result, profile = _compute_for_user(db, current_user, financial_year)
    return {
        "financial_year": result["financial_year"],
        "assessment_year": result["assessment_year"],
        "fy_label": result["fy_label"],
        "recommended_regime": result["recommended_regime"],
        "estimated_savings": result["estimated_savings"],
        "breakeven_extra_deduction_old": result["breakeven_extra_deduction_old"],
        "old_regime": {
            "total_tax": result["old_regime"]["total_tax"],
            "deduction_items": result["old_regime"]["deduction_items"],
            "hra_details": result["old_regime"]["hra_details"],
            "hra_exemption": result["old_regime"]["hra_exemption"],
            "standard_deduction": result["old_regime"]["standard_deduction"],
            "sec_24b_benefit": result["old_regime"]["sec_24b_benefit"],
        },
        "new_regime": {
            "total_tax": result["new_regime"]["total_tax"],
            "deduction_items": result["new_regime"]["deduction_items"],
            "standard_deduction": result["new_regime"]["standard_deduction"],
        },
        "recommendations": result["recommendations"],
        "hra_note": result["hra_note"],
        "city": profile.city,
        "disclaimer": result["disclaimer"],
    }


# ---------- Reports & PDF ----------

@app.get("/api/reports")
def list_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(TaxReport)
        .where(TaxReport.user_id == current_user.id)
        .order_by(desc(TaxReport.created_at))
    ).all()
    items = []
    for r in rows:
        try:
            summary = json.loads(r.summary_json)
        except Exception:
            summary = {}
        items.append(
            {
                "id": r.id,
                "financial_year": r.financial_year,
                "assessment_year": r.assessment_year,
                "title": r.title,
                "file_name": r.file_name,
                "summary": summary,
                "created_at": r.created_at.isoformat(),
            }
        )
    return items


@app.post("/api/reports/generate", status_code=status.HTTP_201_CREATED)
def generate_report(
    payload: ReportGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    result, profile = _compute_for_user(db, current_user, payload.financial_year)
    fy_slug = result["financial_year"].replace("-", "_")
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    safe_title = (payload.title or f"Tax Planning Report (FY {result['financial_year']})").strip()
    file_name = f"tax_report_{current_user.id}_{fy_slug}_{timestamp}.pdf"
    output_path = REPORTS_DIR / file_name

    # Save snapshot calculation record
    calc = TaxCalculation(
        user_id=current_user.id,
        financial_year=result["financial_year"],
        assessment_year=result["assessment_year"],
        regime_selected=result["selected_regime"],
        gross_total_income=result["old_regime"]["gross_total_unadjusted"],
        old_taxable_income=result["old_regime"]["taxable_income"],
        old_total_tax=result["old_regime"]["total_tax"],
        new_taxable_income=result["new_regime"]["taxable_income"],
        new_total_tax=result["new_regime"]["total_tax"],
        recommended_regime=result["recommended_regime"],
        estimated_savings=result["estimated_savings"],
        result_json=json.dumps(result),
    )
    db.add(calc)
    db.flush()

    generate_tax_pdf(
        output_path=output_path,
        title=safe_title,
        user_name=current_user.full_name,
        user_email=current_user.email,
        profile={
            "city": profile.city,
            "age": profile.age,
            "employment_type": profile.employment_type,
            "pan_masked": profile.pan_masked,
        },
        result=result,
    )

    summary = {
        "recommended_regime": result["recommended_regime"],
        "estimated_savings": result["estimated_savings"],
        "old_total_tax": result["old_regime"]["total_tax"],
        "new_total_tax": result["new_regime"]["total_tax"],
        "gross_income": result["old_regime"]["gross_total_unadjusted"],
    }
    report = TaxReport(
        user_id=current_user.id,
        calculation_id=calc.id,
        financial_year=result["financial_year"],
        assessment_year=result["assessment_year"],
        title=safe_title,
        file_name=file_name,
        summary_json=json.dumps(summary),
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    return {
        "id": report.id,
        "financial_year": report.financial_year,
        "assessment_year": report.assessment_year,
        "title": report.title,
        "file_name": report.file_name,
        "summary": summary,
        "created_at": report.created_at.isoformat(),
    }


@app.get("/api/reports/{report_id}/download")
def download_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    report = db.scalar(
        select(TaxReport).where(TaxReport.id == report_id, TaxReport.user_id == current_user.id)
    )
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")
    # Prevent path traversal
    safe_name = Path(report.file_name).name
    file_path = (REPORTS_DIR / safe_name).resolve()
    if not file_path.is_relative_to(REPORTS_DIR.resolve()):
        raise HTTPException(status_code=404, detail="PDF file not found on server.")
    if not file_path.exists():
        # Serverless fallback: regenerate PDF on the fly from saved calculation snapshot
        profile = _get_or_create_profile(db, current_user)
        if report.calculation and report.calculation.result_json:
            result = json.loads(report.calculation.result_json)
        else:
            result, _ = _compute_for_user(db, current_user, report.financial_year)
        generate_tax_pdf(
            output_path=file_path,
            title=report.title,
            user_name=current_user.full_name,
            user_email=current_user.email,
            profile={
                "city": profile.city,
                "age": profile.age,
                "employment_type": profile.employment_type,
                "pan_masked": profile.pan_masked,
            },
            result=result,
        )
    download_name = re.sub(r"[^A-Za-z0-9._-]+", "_", report.title).strip("_") or safe_name
    if not download_name.lower().endswith(".pdf"):
        download_name += ".pdf"
    return FileResponse(
        path=str(file_path),
        media_type="application/pdf",
        filename=download_name,
    )


@app.delete("/api/reports/{report_id}")
def delete_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    report = db.scalar(
        select(TaxReport).where(TaxReport.id == report_id, TaxReport.user_id == current_user.id)
    )
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")
    safe_name = Path(report.file_name).name
    file_path = (REPORTS_DIR / safe_name).resolve()
    if file_path.is_relative_to(REPORTS_DIR.resolve()) and file_path.exists():
        try:
            file_path.unlink()
        except OSError:
            pass
    db.delete(report)
    db.commit()
    return {"status": "deleted"}


# ---------- AI Tax Assistant ----------

@app.get("/api/assistant/status")
def assistant_status(current_user: User = Depends(get_current_user)) -> dict[str, Any]:
    _ = current_user
    provider = settings.active_ai_provider
    return {
        "provider": provider,
        "live_llm": provider in {"gemini", "openai"},
        "label": (
            f"Google Gemini ({settings.GEMINI_MODEL})"
            if provider == "gemini"
            else (f"OpenAI ({settings.OPENAI_MODEL})" if provider == "openai" else "TaxPilot Built-in Advisory Engine")
        ),
    }


@app.get("/api/assistant/history")
def get_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.user_id == current_user.id)
        .order_by(ChatMessage.created_at.asc(), ChatMessage.id.asc())
        .limit(100)
    ).all()
    return [
        {
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "provider": m.provider,
            "created_at": m.created_at.isoformat(),
        }
        for m in rows
    ]


@app.post("/api/assistant/chat")
async def chat_with_assistant(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    tax_context, _ = _compute_for_user(db, current_user, payload.financial_year)

    recent_rows = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.user_id == current_user.id)
        .order_by(desc(ChatMessage.id))
        .limit(10)
    ).all()
    history = [{"role": m.role, "content": m.content} for m in reversed(recent_rows)]

    user_msg = ChatMessage(
        user_id=current_user.id,
        role="user",
        content=payload.message,
        provider="user",
    )
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    reply_text, provider_used = await generate_assistant_reply(
        question=payload.message,
        history=history,
        tax_context=tax_context,
        user_name=current_user.full_name,
    )

    assistant_msg = ChatMessage(
        user_id=current_user.id,
        role="assistant",
        content=reply_text,
        provider=provider_used,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return {
        "user_message": {
            "id": user_msg.id,
            "role": "user",
            "content": user_msg.content,
            "created_at": user_msg.created_at.isoformat(),
        },
        "assistant_message": {
            "id": assistant_msg.id,
            "role": "assistant",
            "content": assistant_msg.content,
            "provider": assistant_msg.provider,
            "created_at": assistant_msg.created_at.isoformat(),
        },
    }


@app.delete("/api/assistant/history")
def clear_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    rows = db.scalars(select(ChatMessage).where(ChatMessage.user_id == current_user.id)).all()
    for m in rows:
        db.delete(m)
    db.commit()
    return {"status": "cleared"}
