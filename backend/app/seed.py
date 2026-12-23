from __future__ import annotations

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import REPORTS_DIR, get_settings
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
from app.security import hash_password
from app.tax_engine import calculate_tax_comparison

DEMO_EMAIL = "demo@smarttax.in"
DEMO_PASSWORD = "Demo@2026!"


def seed_demo_data(db: Session) -> None:
    settings = get_settings()
    if not settings.ENABLE_DEMO_USER:
        return

    existing = db.scalar(select(User).where(User.email == DEMO_EMAIL))
    if existing:
        return

    user = User(
        email=DEMO_EMAIL,
        full_name="Aarav Sharma",
        password_hash=hash_password(DEMO_PASSWORD),
        is_active=True,
    )
    db.add(user)
    db.flush()

    profile = UserProfile(
        user_id=user.id,
        age=31,
        residential_status="resident",
        employment_type="salaried_private",
        city="Bengaluru",
        financial_year="2026-27",
        preferred_regime="auto",
        pan_masked="XXXXXX482K",
        phone="+91 98765 43210",
        theme="light",
        email_reminders=True,
        auto_save_calcs=True,
    )
    db.add(profile)

    income = IncomeDetail(
        user_id=user.id,
        financial_year="2026-27",
        annual_salary=1_260_000,
        basic_salary=900_000,
        dearness_allowance=0,
        hra_received=420_000,
        rent_paid=480_000,
        is_metro=True,
        other_allowances=180_000,
        employer_nps=72_000,
        employer_epf=72_000,
        professional_tax=2_400,
        business_income=0,
        rental_income=180_000,
        municipal_taxes_paid=12_000,
        home_loan_interest_let_out=60_000,
        home_loan_interest_self_occupied=0,
        interest_income_savings=18_500,
        interest_income_fd=42_000,
        other_income=15_000,
    )
    db.add(income)

    deduction = Deduction(
        user_id=user.id,
        financial_year="2026-27",
        sec_80c_epf_ppf=72_000,
        sec_80c_elss=35_000,
        sec_80c_lic=18_000,
        sec_80c_home_principal=0,
        sec_80c_others=0,
        sec_80ccd_1b_nps=25_000,
        sec_80d_self_family=22_000,
        sec_80d_self_senior=False,
        sec_80d_parents=32_000,
        sec_80d_parents_senior=True,
        sec_80d_preventive=4_000,
        sec_80e_education_interest=0,
        sec_80g_100_no_limit=10_000,
        sec_80g_50_no_limit=0,
        sec_80g_100_with_limit=0,
        sec_80g_50_with_limit=0,
        other_chapter_via_old=0,
    )
    db.add(deduction)
    db.flush()

    inc_dict = {
        "annual_salary": income.annual_salary,
        "basic_salary": income.basic_salary,
        "dearness_allowance": income.dearness_allowance,
        "hra_received": income.hra_received,
        "rent_paid": income.rent_paid,
        "is_metro": income.is_metro,
        "other_allowances": income.other_allowances,
        "employer_nps": income.employer_nps,
        "employer_epf": income.employer_epf,
        "professional_tax": income.professional_tax,
        "business_income": income.business_income,
        "rental_income": income.rental_income,
        "municipal_taxes_paid": income.municipal_taxes_paid,
        "home_loan_interest_let_out": income.home_loan_interest_let_out,
        "home_loan_interest_self_occupied": income.home_loan_interest_self_occupied,
        "interest_income_savings": income.interest_income_savings,
        "interest_income_fd": income.interest_income_fd,
        "other_income": income.other_income,
    }
    ded_dict = {
        "sec_80c_epf_ppf": deduction.sec_80c_epf_ppf,
        "sec_80c_elss": deduction.sec_80c_elss,
        "sec_80c_lic": deduction.sec_80c_lic,
        "sec_80c_home_principal": deduction.sec_80c_home_principal,
        "sec_80c_others": deduction.sec_80c_others,
        "sec_80ccd_1b_nps": deduction.sec_80ccd_1b_nps,
        "sec_80d_self_family": deduction.sec_80d_self_family,
        "sec_80d_self_senior": deduction.sec_80d_self_senior,
        "sec_80d_parents": deduction.sec_80d_parents,
        "sec_80d_parents_senior": deduction.sec_80d_parents_senior,
        "sec_80d_preventive": deduction.sec_80d_preventive,
        "sec_80e_education_interest": deduction.sec_80e_education_interest,
        "sec_80g_100_no_limit": deduction.sec_80g_100_no_limit,
        "sec_80g_50_no_limit": deduction.sec_80g_50_no_limit,
        "sec_80g_100_with_limit": deduction.sec_80g_100_with_limit,
        "sec_80g_50_with_limit": deduction.sec_80g_50_with_limit,
        "other_chapter_via_old": deduction.other_chapter_via_old,
    }

    result = calculate_tax_comparison(
        financial_year="2026-27",
        age=profile.age,
        residential_status=profile.residential_status,
        employment_type=profile.employment_type,
        city=profile.city,
        income=inc_dict,
        deductions=ded_dict,
        selected_regime="auto",
    )

    calc = TaxCalculation(
        user_id=user.id,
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

    file_name = f"tax_report_demo_{user.id}_2026_27.pdf"
    generate_tax_pdf(
        output_path=REPORTS_DIR / file_name,
        title="Annual Tax Planning & Regime Comparison Report",
        user_name=user.full_name,
        user_email=user.email,
        profile={
            "city": profile.city,
            "age": profile.age,
            "employment_type": profile.employment_type,
            "pan_masked": profile.pan_masked,
        },
        result=result,
    )
    report = TaxReport(
        user_id=user.id,
        calculation_id=calc.id,
        financial_year=result["financial_year"],
        assessment_year=result["assessment_year"],
        title="Sample Annual Tax Planning Report (FY 2026-27)",
        file_name=file_name,
        summary_json=json.dumps(
            {
                "recommended_regime": result["recommended_regime"],
                "estimated_savings": result["estimated_savings"],
                "old_total_tax": result["old_regime"]["total_tax"],
                "new_total_tax": result["new_regime"]["total_tax"],
                "gross_income": result["old_regime"]["gross_total_unadjusted"],
            }
        ),
    )
    db.add(report)

    db.add(
        ChatMessage(
            user_id=user.id,
            role="assistant",
            provider="builtin",
            content=(
                "Welcome to **AI Smart Tax Planner & Optimizer**, Aarav! I have loaded your sample **FY 2026-27 (AY 2027-28)** "
                "salaried taxpayer profile (Bengaluru).\n\n"
                "Ask me anything like:\n"
                "- *Which tax regime is better for me?*\n"
                "- *How can I reduce my income tax?*\n"
                "- *What deductions can I claim?*\n"
                "- *How much tax should I pay?*"
            ),
        )
    )

    db.commit()
