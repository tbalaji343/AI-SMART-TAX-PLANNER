from __future__ import annotations

import pytest

from app.tax_engine import calculate_tax_comparison, compute_hra_exemption, get_fy_rules


def _empty_income(**overrides):
    data = {
        "annual_salary": 0,
        "basic_salary": 0,
        "dearness_allowance": 0,
        "hra_received": 0,
        "rent_paid": 0,
        "is_metro": True,
        "other_allowances": 0,
        "employer_nps": 0,
        "employer_epf": 0,
        "professional_tax": 0,
        "business_income": 0,
        "rental_income": 0,
        "municipal_taxes_paid": 0,
        "home_loan_interest_let_out": 0,
        "home_loan_interest_self_occupied": 0,
        "interest_income_savings": 0,
        "interest_income_fd": 0,
        "other_income": 0,
    }
    data.update(overrides)
    return data


def _empty_deductions(**overrides):
    data = {
        "sec_80c_epf_ppf": 0,
        "sec_80c_elss": 0,
        "sec_80c_lic": 0,
        "sec_80c_home_principal": 0,
        "sec_80c_others": 0,
        "sec_80ccd_1b_nps": 0,
        "sec_80d_self_family": 0,
        "sec_80d_self_senior": False,
        "sec_80d_parents": 0,
        "sec_80d_parents_senior": False,
        "sec_80d_preventive": 0,
        "sec_80e_education_interest": 0,
        "sec_80g_100_no_limit": 0,
        "sec_80g_50_no_limit": 0,
        "sec_80g_100_with_limit": 0,
        "sec_80g_50_with_limit": 0,
        "other_chapter_via_old": 0,
    }
    data.update(overrides)
    return data


def test_fy26_27_salaried_1275k_is_zero_tax_new_regime():
    res = calculate_tax_comparison(
        financial_year="2026-27",
        age=30,
        residential_status="resident",
        employment_type="salaried_private",
        city="Bengaluru",
        income=_empty_income(annual_salary=1_275_000),
        deductions=_empty_deductions(),
    )
    assert res["new_regime"]["standard_deduction"] == 75_000
    assert res["new_regime"]["taxable_income"] == 1_200_000
    assert res["new_regime"]["slab_tax"] == 60_000
    assert res["new_regime"]["rebate_87a"] == 60_000
    assert res["new_regime"]["total_tax"] == 0
    assert res["recommended_regime"] == "new"


def test_fy26_27_marginal_relief_above_12_lakh():
    # Taxable income = 12,10,000 -> excess over 12L is 10,000
    res = calculate_tax_comparison(
        financial_year="2026-27",
        age=32,
        residential_status="resident",
        employment_type="salaried_private",
        city="Mumbai",
        income=_empty_income(annual_salary=1_285_000),
        deductions=_empty_deductions(),
    )
    assert res["new_regime"]["taxable_income"] == 1_210_000
    assert res["new_regime"]["tax_after_rebate"] == 10_000
    assert res["new_regime"]["total_tax"] == 10_400  # 10,000 + 4% cess


def test_fy26_27_hra_bengaluru_metro_50_percent():
    fy26 = get_fy_rules("2026-27")
    hra26 = compute_hra_exemption(
        basic_salary=600_000,
        dearness_allowance=0,
        hra_received=300_000,
        rent_paid=360_000,
        city="Bengaluru",
        is_metro=False,
        fy_rules=fy26,
    )
    assert hra26["applied_pct"] == 50
    assert hra26["exempt"] == 300_000  # min(300k, 360k-60k=300k, 50% of 600k=300k)

    fy25 = get_fy_rules("2025-26")
    hra25 = compute_hra_exemption(
        basic_salary=600_000,
        dearness_allowance=0,
        hra_received=300_000,
        rent_paid=360_000,
        city="Bengaluru",
        is_metro=False,
        fy_rules=fy25,
    )
    assert hra25["applied_pct"] == 40
    assert hra25["exempt"] == 240_000


def test_old_regime_beats_new_with_heavy_deductions():
    res = calculate_tax_comparison(
        financial_year="2026-27",
        age=35,
        residential_status="resident",
        employment_type="salaried_private",
        city="Delhi",
        income=_empty_income(
            annual_salary=1_100_000,
            basic_salary=800_000,
            hra_received=400_000,
            rent_paid=480_000,
            is_metro=True,
            home_loan_interest_self_occupied=200_000,
            professional_tax=2_500,
        ),
        deductions=_empty_deductions(
            sec_80c_epf_ppf=150_000,
            sec_80ccd_1b_nps=50_000,
            sec_80d_self_family=25_000,
            sec_80d_parents=50_000,
            sec_80d_parents_senior=True,
        ),
    )
    assert res["old_regime"]["total_tax"] < res["new_regime"]["total_tax"]
    assert res["recommended_regime"] == "old"
    assert res["estimated_savings"] > 0


def test_employer_nps_allowed_in_both_regimes():
    res = calculate_tax_comparison(
        financial_year="2026-27",
        age=30,
        residential_status="resident",
        employment_type="salaried_private",
        city="Mumbai",
        income=_empty_income(annual_salary=1_600_000, basic_salary=1_000_000, employer_nps=140_000),
        deductions=_empty_deductions(),
    )
    # New regime allows 14% of Basic = 1,40,000; Old private allows 10% = 1,00,000
    assert res["new_regime"]["chapter_via_deductions"] == 140_000
    assert res["old_regime"]["chapter_via_deductions"] == 100_000


def test_fy24_25_new_regime_775k_zero_tax():
    res = calculate_tax_comparison(
        financial_year="2024-25",
        age=28,
        residential_status="resident",
        employment_type="salaried_private",
        city="Pune",
        income=_empty_income(annual_salary=775_000),
        deductions=_empty_deductions(),
    )
    assert res["new_regime"]["taxable_income"] == 700_000
    assert res["new_regime"]["total_tax"] == 0
    assert res["assessment_year"] == "2025-26"


def test_senior_citizen_old_regime_and_80ttb():
    res = calculate_tax_comparison(
        financial_year="2026-27",
        age=66,
        residential_status="resident",
        employment_type="pensioner",
        city="Chennai",
        income=_empty_income(annual_salary=400_000, interest_income_fd=45_000, interest_income_savings=10_000),
        deductions=_empty_deductions(),
    )
    assert res["age_category"] == "senior_60_79"
    # Old regime allows 80TTB up to 50,000
    ttb_item = next(d for d in res["old_regime"]["deduction_items"] if d["section"] == "80TTB")
    assert ttb_item["allowed"] == 50_000


def test_surcharge_and_marginal_relief_at_50_lakh():
    res = calculate_tax_comparison(
        financial_year="2026-27",
        age=40,
        residential_status="resident",
        employment_type="self_employed",
        city="Mumbai",
        income=_empty_income(business_income=5_050_000),
        deductions=_empty_deductions(),
    )
    assert res["new_regime"]["surcharge_rate_pct"] == 10.0
    assert res["new_regime"]["surcharge_marginal_relief"] > 0
