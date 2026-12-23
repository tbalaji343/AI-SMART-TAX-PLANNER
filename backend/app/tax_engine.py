from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

RULES_PATH = Path(__file__).resolve().parent / "tax_rules.json"


@lru_cache
def load_tax_rules() -> dict[str, Any]:
    return json.loads(RULES_PATH.read_text(encoding="utf-8"))


def get_fy_rules(financial_year: str) -> dict[str, Any]:
    rules = load_tax_rules()
    fy_map = rules["financial_years"]
    if financial_year not in fy_map:
        return fy_map[rules["default_fy"]]
    return fy_map[financial_year]


def get_age_category(age: int) -> str:
    if age >= 80:
        return "super_senior_80_plus"
    if age >= 60:
        return "senior_60_79"
    return "below_60"


def _round_rupee(value: float) -> float:
    return float(round(max(0.0, value), 0))


def _round_income_10(value: float) -> float:
    """Section 288A: Total income rounded off to nearest multiple of 10."""
    val = max(0.0, value)
    return float(round(val / 10.0) * 10)


def compute_slab_tax(taxable_income: float, slabs: list[dict[str, Any]]) -> tuple[float, list[dict[str, Any]]]:
    total_tax = 0.0
    breakdown: list[dict[str, Any]] = []
    for slab in slabs:
        lo = float(slab["min"])
        hi = float(slab["max"]) if slab["max"] is not None else None
        rate = float(slab["rate"])
        if taxable_income <= lo:
            slab_income = 0.0
        elif hi is None:
            slab_income = taxable_income - lo
        else:
            slab_income = min(taxable_income, hi) - lo
        slab_tax = slab_income * rate
        total_tax += slab_tax
        if hi is None:
            label = f"Above ₹{int(lo):,}"
        else:
            label = f"₹{int(lo):,} – ₹{int(hi):,}"
        breakdown.append(
            {
                "label": label,
                "min": lo,
                "max": hi,
                "rate_pct": round(rate * 100, 1),
                "taxable_in_slab": round(slab_income, 2),
                "tax": round(slab_tax, 2),
            }
        )
    return round(total_tax, 2), breakdown


def compute_marginal_rate(taxable_income: float, slabs: list[dict[str, Any]]) -> float:
    for slab in slabs:
        lo = float(slab["min"])
        hi = float(slab["max"]) if slab["max"] is not None else None
        if hi is None or (taxable_income > lo and taxable_income <= hi):
            return float(slab["rate"]) * 100
    return 0.0


def compute_surcharge_with_marginal_relief(
    taxable_income: float,
    base_tax: float,
    slabs: list[dict[str, Any]],
    surcharge_rules: list[dict[str, Any]],
) -> tuple[float, float, float]:
    """Return (surcharge_rate_pct, final_surcharge, marginal_relief)."""
    if base_tax <= 0 or not surcharge_rules:
        return 0.0, 0.0, 0.0

    sorted_rules = sorted(surcharge_rules, key=lambda r: float(r["threshold"]))
    applicable_rate = 0.0
    applicable_threshold = 0.0
    prev_rate = 0.0
    for rule in sorted_rules:
        threshold = float(rule["threshold"])
        if taxable_income > threshold:
            prev_rate = applicable_rate
            applicable_rate = float(rule["rate"])
            applicable_threshold = threshold
        else:
            break

    if applicable_rate <= 0:
        return 0.0, 0.0, 0.0

    raw_surcharge = base_tax * applicable_rate
    total_with_surcharge = base_tax + raw_surcharge

    # Tax + surcharge at the threshold itself
    tax_at_threshold, _ = compute_slab_tax(applicable_threshold, slabs)
    total_at_threshold = tax_at_threshold * (1.0 + prev_rate)
    excess_income = taxable_income - applicable_threshold

    max_allowed_total = total_at_threshold + excess_income
    marginal_relief = 0.0
    final_surcharge = raw_surcharge
    if total_with_surcharge > max_allowed_total:
        marginal_relief = total_with_surcharge - max_allowed_total
        final_surcharge = max(0.0, raw_surcharge - marginal_relief)

    return round(applicable_rate * 100, 1), round(final_surcharge, 2), round(marginal_relief, 2)


def compute_hra_exemption(
    basic_salary: float,
    dearness_allowance: float,
    hra_received: float,
    rent_paid: float,
    city: str,
    is_metro: bool | None,
    fy_rules: dict[str, Any],
) -> dict[str, Any]:
    metro_cities = [c.lower() for c in fy_rules.get("hra_metro_cities", [])]
    city_matches_metro = city.strip().lower() in metro_cities if city else False
    effective_metro = city_matches_metro if is_metro is None else (is_metro or city_matches_metro)
    pct = float(fy_rules["hra_metro_rate"] if effective_metro else fy_rules["hra_non_metro_rate"])

    salary_for_hra = max(0.0, basic_salary) + max(0.0, dearness_allowance)
    if hra_received <= 0 or rent_paid <= 0 or salary_for_hra <= 0:
        return {
            "exempt": 0.0,
            "taxable": round(max(0.0, hra_received), 2),
            "actual_hra": round(max(0.0, hra_received), 2),
            "rent_minus_10pct": 0.0,
            "salary_pct_cap": round(salary_for_hra * pct, 2),
            "applied_pct": int(pct * 100),
            "is_metro": effective_metro,
            "metro_cities": fy_rules.get("hra_metro_cities", []),
        }

    cond_actual = hra_received
    cond_rent = max(0.0, rent_paid - 0.10 * salary_for_hra)
    cond_pct = salary_for_hra * pct
    exempt = min(cond_actual, cond_rent, cond_pct)
    return {
        "exempt": round(exempt, 2),
        "taxable": round(max(0.0, hra_received - exempt), 2),
        "actual_hra": round(cond_actual, 2),
        "rent_minus_10pct": round(cond_rent, 2),
        "salary_pct_cap": round(cond_pct, 2),
        "applied_pct": int(pct * 100),
        "is_metro": effective_metro,
        "metro_cities": fy_rules.get("hra_metro_cities", []),
    }


def _compute_single_regime(
    *,
    regime_key: str,  # "old" or "new"
    fy_rules: dict[str, Any],
    age: int,
    residential_status: str,
    employment_type: str,
    city: str,
    income: dict[str, Any],
    deductions: dict[str, Any],
) -> dict[str, Any]:
    caps = fy_rules["deduction_caps"]
    is_resident = residential_status == "resident"
    is_senior = age >= 60
    age_cat = get_age_category(age)
    is_salaried = employment_type in {"salaried_private", "salaried_govt", "pensioner"}
    is_govt = employment_type == "salaried_govt"

    annual_salary = float(income.get("annual_salary", 0.0))
    basic_salary = float(income.get("basic_salary", 0.0))
    da = float(income.get("dearness_allowance", 0.0))
    hra_received = float(income.get("hra_received", 0.0))
    rent_paid = float(income.get("rent_paid", 0.0))
    is_metro = income.get("is_metro")
    other_allowances = float(income.get("other_allowances", 0.0))
    employer_nps = float(income.get("employer_nps", 0.0))
    employer_epf = float(income.get("employer_epf", 0.0))
    prof_tax = float(income.get("professional_tax", 0.0))
    business_income = float(income.get("business_income", 0.0))
    rental_income = float(income.get("rental_income", 0.0))
    municipal_taxes = float(income.get("municipal_taxes_paid", 0.0))
    hl_interest_let_out = float(income.get("home_loan_interest_let_out", 0.0))
    hl_interest_self = float(income.get("home_loan_interest_self_occupied", 0.0))
    int_savings = float(income.get("interest_income_savings", 0.0))
    int_fd = float(income.get("interest_income_fd", 0.0))
    other_income = float(income.get("other_income", 0.0))

    # Effective Basic+DA fallback (if user entered annual_salary but left basic_salary blank)
    salary_base_for_hra_nps = (basic_salary + da) if (basic_salary + da) > 0 else (annual_salary * 0.50)

    # Gross Salary (annual_salary + HRA + other allowances)
    gross_salary = annual_salary + hra_received + other_allowances
    total_interest_income = int_savings + int_fd

    # Gross Income before regime-specific exemptions & deductions
    gross_total_unadjusted = gross_salary + business_income + rental_income + total_interest_income + other_income

    # Regime-specific config
    if regime_key == "new":
        rcfg = fy_rules["new_regime"]
        slabs = rcfg["slabs"]
    else:
        rcfg = fy_rules["old_regime"]
        slabs = rcfg["slabs_by_age"][age_cat]

    # 1. Salary head exemptions & standard deduction
    std_deduction = min(gross_salary, float(rcfg["standard_deduction"])) if is_salaried and gross_salary > 0 else 0.0
    hra_calc = compute_hra_exemption(
        basic_salary=basic_salary if (basic_salary + da) > 0 else (annual_salary * 0.50 if hra_received > 0 else 0.0),
        dearness_allowance=da,
        hra_received=hra_received,
        rent_paid=rent_paid,
        city=city,
        is_metro=is_metro,
        fy_rules=fy_rules,
    )
    hra_exemption = hra_calc["exempt"] if regime_key == "old" else 0.0
    prof_tax_ded = min(prof_tax, float(fy_rules["professional_tax_cap_old"])) if (regime_key == "old" and is_salaried) else 0.0
    net_salary = max(0.0, gross_salary - std_deduction - hra_exemption - prof_tax_ded)

    # 2. House property head
    std_hp_rate = float(fy_rules["house_property_std_deduction_rate"])
    let_out_nav = max(0.0, rental_income - municipal_taxes)
    let_out_std_ded = let_out_nav * std_hp_rate
    let_out_income = let_out_nav - let_out_std_ded - hl_interest_let_out

    if regime_key == "old":
        self_occ_loss = -min(hl_interest_self, float(caps["sec_24b_self_occupied"]))
        raw_hp = let_out_income + self_occ_loss
        # Overall house property loss set-off against other heads capped at ₹2L
        hp_income = max(raw_hp, -float(fy_rules["house_property_loss_cap_old"]))
        sec_24b_benefit = min(hl_interest_self, float(caps["sec_24b_self_occupied"])) + min(
            hl_interest_let_out, let_out_nav
        )
    else:
        # New regime: no self-occupied interest deduction; loss from let-out cannot be set off against other heads
        hp_income = max(0.0, let_out_income)
        sec_24b_benefit = 0.0

    # Gross Total Income (GTI) after head-level adjustments
    gross_total_income = max(0.0, net_salary + business_income + hp_income + total_interest_income + other_income)

    # 3. Chapter VI-A Deductions
    deduction_items: list[dict[str, Any]] = []

    def add_item(code: str, name: str, claimed: float, allowed: float, cap: float | None, eligible: bool, note: str = "") -> None:
        deduction_items.append(
            {
                "section": code,
                "name": name,
                "claimed": round(max(0.0, claimed), 2),
                "allowed": round(max(0.0, allowed), 2),
                "cap": cap,
                "eligible": eligible,
                "note": note,
            }
        )

    # Section 80CCD(2) — available in BOTH regimes (14% New for all; 10% private / 14% govt in Old)
    if regime_key == "new":
        nps_pct = float(caps["sec_80ccd_2_new_pct"])
    else:
        nps_pct = float(caps["sec_80ccd_2_old_govt_pct"] if is_govt else caps["sec_80ccd_2_old_private_pct"])
    sec_80ccd2_cap = round(salary_base_for_hra_nps * nps_pct, 2) if is_salaried else 0.0
    sec_80ccd2_allowed = min(employer_nps, sec_80ccd2_cap) if is_salaried else 0.0
    perq_cap = float(fy_rules["employer_perquisite_cap"])
    perq_warning = (
        f"Note: Combined employer EPF+NPS (₹{int(employer_epf + employer_nps):,}) exceeds ₹7.5L aggregate cap; excess is taxable as perquisite."
        if (employer_epf + employer_nps) > perq_cap
        else f"Up to {int(nps_pct * 100)}% of Basic+DA ({'both private & govt' if regime_key == 'new' else ('govt' if is_govt else 'private sector')})."
    )

    if regime_key == "old":
        # 80C combined
        total_80c_claimed = (
            float(deductions.get("sec_80c_epf_ppf", 0.0))
            + float(deductions.get("sec_80c_elss", 0.0))
            + float(deductions.get("sec_80c_lic", 0.0))
            + float(deductions.get("sec_80c_home_principal", 0.0))
            + float(deductions.get("sec_80c_others", 0.0))
        )
        sec_80c_allowed = min(total_80c_claimed, float(caps["sec_80c"]))
        add_item("80C", "EPF / PPF / ELSS / LIC / Home Loan Principal / Tuition", total_80c_claimed, sec_80c_allowed, float(caps["sec_80c"]), True, "Combined cap ₹1,50,000 (incl. 80CCC & 80CCD(1)).")

        # 80CCD(1B)
        nps_1b_claimed = float(deductions.get("sec_80ccd_1b_nps", 0.0))
        nps_1b_allowed = min(nps_1b_claimed, float(caps["sec_80ccd_1b"]))
        add_item("80CCD(1B)", "Self NPS Contribution (Additional)", nps_1b_claimed, nps_1b_allowed, float(caps["sec_80ccd_1b"]), True, "Over & above ₹1.5L Section 80C limit.")

        # 80CCD(2)
        add_item("80CCD(2)", "Employer NPS Contribution", employer_nps, sec_80ccd2_allowed, sec_80ccd2_cap, is_salaried, perq_warning)

        # 80D Health Insurance (preventive check-up ₹5,000 cap sits inside overall limits)
        self_senior_flag = bool(deductions.get("sec_80d_self_senior", False)) or is_senior
        parents_senior_flag = bool(deductions.get("sec_80d_parents_senior", False))
        self_cap = float(caps["sec_80d_self_senior"] if self_senior_flag else caps["sec_80d_self_below_60"])
        parents_cap = float(caps["sec_80d_parents_senior"] if parents_senior_flag else caps["sec_80d_parents_below_60"])
        prev_claimed = float(deductions.get("sec_80d_preventive", 0.0))
        prev_capped = min(prev_claimed, float(caps["sec_80d_preventive"]))
        d_self_claimed = float(deductions.get("sec_80d_self_family", 0.0))
        d_parents_claimed = float(deductions.get("sec_80d_parents", 0.0))

        d_self_allowed = min(d_self_claimed + prev_capped, self_cap)
        leftover_prev = max(0.0, prev_capped - max(0.0, self_cap - d_self_claimed))
        d_parents_allowed = min(d_parents_claimed + leftover_prev, parents_cap)
        d_total_claimed = d_self_claimed + d_parents_claimed + prev_claimed
        d_total_allowed = d_self_allowed + d_parents_allowed
        add_item("80D", "Health Insurance & Preventive Check-up", d_total_claimed, d_total_allowed, self_cap + parents_cap, True, f"Self cap ₹{int(self_cap):,}, Parents cap ₹{int(parents_cap):,}, Preventive ₹5,000 sub-limit.")

        # 80E Education Loan Interest
        sec_80e_claimed = float(deductions.get("sec_80e_education_interest", 0.0))
        add_item("80E", "Education Loan Interest", sec_80e_claimed, sec_80e_claimed, None, True, "No upper monetary limit for up to 8 assessment years.")

        # 80G Donations (with Adjusted GTI 10% qualifying limit calculation)
        g_100_nl = float(deductions.get("sec_80g_100_no_limit", 0.0))
        g_50_nl = float(deductions.get("sec_80g_50_no_limit", 0.0))
        g_100_wl = float(deductions.get("sec_80g_100_with_limit", 0.0))
        g_50_wl = float(deductions.get("sec_80g_50_with_limit", 0.0))
        g_claimed = g_100_nl + g_50_nl + g_100_wl + g_50_wl

        # 80TTA / 80TTB
        if is_senior and is_resident:
            tt_claimed = int_savings + int_fd
            tt_allowed = min(tt_claimed, float(caps["sec_80ttb"]))
            add_item("80TTB", "Senior Citizen Deposit Interest (Savings + FD)", tt_claimed, tt_allowed, float(caps["sec_80ttb"]), True, "Resident senior citizens (60+) only.")
        else:
            tt_claimed = int_savings
            tt_allowed = min(tt_claimed, float(caps["sec_80tta"]))
            add_item("80TTA", "Savings Account Interest", tt_claimed, tt_allowed, float(caps["sec_80tta"]), True, "Below 60 years only; FD interest not eligible.")

        other_via_claimed = float(deductions.get("other_chapter_via_old", 0.0))
        add_item("Other VI-A", "Other Eligible Chapter VI-A Deductions", other_via_claimed, other_via_claimed, None, True, "e.g., 80GG, 80DD, 80DDB, 80U (subject to statutory caps).")

        pre_80g_ded = sec_80c_allowed + nps_1b_allowed + sec_80ccd2_allowed + d_total_allowed + sec_80e_claimed + tt_allowed + other_via_claimed
        adjusted_gti = max(0.0, gross_total_income - pre_80g_ded)
        qualifying_limit = 0.10 * adjusted_gti
        g_100_wl_used = min(g_100_wl, qualifying_limit)
        remaining_ql = max(0.0, qualifying_limit - g_100_wl_used)
        g_50_wl_used = min(g_50_wl, remaining_ql)
        sec_80g_allowed = g_100_nl + (0.50 * g_50_nl) + g_100_wl_used + (0.50 * g_50_wl_used)
        # Insert 80G cleanly right after 80E
        deduction_items.insert(
            5,
            {
                "section": "80G",
                "name": "Charitable Donations",
                "claimed": round(g_claimed, 2),
                "allowed": round(sec_80g_allowed, 2),
                "cap": None,
                "eligible": True,
                "note": "Cash donations > ₹2,000 disallowed. Qualifying limit: 10% of Adjusted GTI.",
            },
        )

        # Also add informational rows for salary/HP exemptions already factored into heads
        total_chapter_via = pre_80g_ded + sec_80g_allowed
    else:
        # New Tax Regime — only Employer NPS u/s 80CCD(2) applies from Chapter VI-A
        total_80c_claimed = (
            float(deductions.get("sec_80c_epf_ppf", 0.0))
            + float(deductions.get("sec_80c_elss", 0.0))
            + float(deductions.get("sec_80c_lic", 0.0))
            + float(deductions.get("sec_80c_home_principal", 0.0))
            + float(deductions.get("sec_80c_others", 0.0))
        )
        d_total_claimed = (
            float(deductions.get("sec_80d_self_family", 0.0))
            + float(deductions.get("sec_80d_parents", 0.0))
            + float(deductions.get("sec_80d_preventive", 0.0))
        )
        g_claimed = (
            float(deductions.get("sec_80g_100_no_limit", 0.0))
            + float(deductions.get("sec_80g_50_no_limit", 0.0))
            + float(deductions.get("sec_80g_100_with_limit", 0.0))
            + float(deductions.get("sec_80g_50_with_limit", 0.0))
        )
        add_item("80CCD(2)", "Employer NPS Contribution", employer_nps, sec_80ccd2_allowed, sec_80ccd2_cap, is_salaried, perq_warning)
        add_item("80C", "EPF / PPF / ELSS / LIC / Home Loan Principal", total_80c_claimed, 0.0, float(caps["sec_80c"]), False, "Not available under New Tax Regime.")
        add_item("80CCD(1B)", "Self NPS Contribution", float(deductions.get("sec_80ccd_1b_nps", 0.0)), 0.0, float(caps["sec_80ccd_1b"]), False, "Not available under New Tax Regime.")
        add_item("80D", "Health Insurance & Preventive Check-up", d_total_claimed, 0.0, None, False, "Not available under New Tax Regime.")
        add_item("80E", "Education Loan Interest", float(deductions.get("sec_80e_education_interest", 0.0)), 0.0, None, False, "Not available under New Tax Regime.")
        add_item("80G", "Charitable Donations", g_claimed, 0.0, None, False, "Not available under New Tax Regime.")
        add_item("80TTA/80TTB", "Savings / Senior Deposit Interest", int_savings + (int_fd if is_senior else 0.0), 0.0, None, False, "Not available under New Tax Regime.")
        total_chapter_via = sec_80ccd2_allowed

    # Net Taxable Income (rounded to nearest ₹10 u/s 288A)
    taxable_income_raw = max(0.0, gross_total_income - total_chapter_via)
    taxable_income = _round_income_10(taxable_income_raw)

    # 4. Slab Tax Calculation
    slab_tax, slab_breakdown = compute_slab_tax(taxable_income, slabs)
    marginal_rate_pct = compute_marginal_rate(taxable_income, slabs)

    # 5. Section 87A Rebate & Marginal Relief on Rebate
    rebate_cfg = rcfg["rebate_87a"]
    rebate_87a = 0.0
    rebate_marginal_relief = 0.0
    max_rebate_income = float(rebate_cfg["max_taxable_income"])
    max_rebate_amt = float(rebate_cfg["max_rebate"])
    rebate_eligible = is_resident or not rebate_cfg.get("resident_only", True)

    if rebate_eligible and slab_tax > 0:
        if taxable_income <= max_rebate_income:
            rebate_87a = min(slab_tax, max_rebate_amt)
        elif rebate_cfg.get("marginal_relief", False):
            # Marginal relief: tax payable cannot exceed income earned above rebate threshold
            excess_over_threshold = taxable_income - max_rebate_income
            if slab_tax > excess_over_threshold:
                rebate_marginal_relief = round(slab_tax - excess_over_threshold, 2)

    tax_after_rebate = max(0.0, slab_tax - rebate_87a - rebate_marginal_relief)

    # 6. Surcharge & Marginal Relief on Surcharge
    surcharge_rate_pct, surcharge, surcharge_marginal_relief = compute_surcharge_with_marginal_relief(
        taxable_income=taxable_income,
        base_tax=tax_after_rebate,
        slabs=slabs,
        surcharge_rules=rcfg["surcharge"],
    )

    # 7. Health & Education Cess (4%)
    cess_rate = float(fy_rules["cess_rate"])
    cess = round((tax_after_rebate + surcharge) * cess_rate, 2)
    total_tax = _round_rupee(tax_after_rebate + surcharge + cess)

    total_exemptions_and_deductions = (
        std_deduction + hra_exemption + prof_tax_ded + sec_24b_benefit + let_out_std_ded + total_chapter_via
    )
    effective_tax_rate = round((total_tax / gross_total_unadjusted) * 100, 2) if gross_total_unadjusted > 0 else 0.0

    return {
        "regime": regime_key,
        "name": rcfg["name"],
        "is_default": bool(rcfg.get("is_default", False)),
        "gross_salary": round(gross_salary, 2),
        "gross_total_unadjusted": round(gross_total_unadjusted, 2),
        "standard_deduction": round(std_deduction, 2),
        "hra_exemption": round(hra_exemption, 2),
        "hra_details": hra_calc,
        "professional_tax": round(prof_tax_ded, 2),
        "house_property_income": round(hp_income, 2),
        "sec_24b_benefit": round(sec_24b_benefit, 2),
        "business_income": round(business_income, 2),
        "interest_income": round(total_interest_income, 2),
        "other_income": round(other_income, 2),
        "gross_total_income": round(gross_total_income, 2),
        "chapter_via_deductions": round(total_chapter_via, 2),
        "total_exemptions_and_deductions": round(total_exemptions_and_deductions, 2),
        "deduction_items": deduction_items,
        "taxable_income": round(taxable_income, 2),
        "slab_breakdown": slab_breakdown,
        "slab_tax": round(slab_tax, 2),
        "rebate_87a": round(rebate_87a, 2),
        "rebate_marginal_relief": round(rebate_marginal_relief, 2),
        "tax_after_rebate": round(tax_after_rebate, 2),
        "surcharge_rate_pct": surcharge_rate_pct,
        "surcharge": round(surcharge, 2),
        "surcharge_marginal_relief": round(surcharge_marginal_relief, 2),
        "cess_rate_pct": round(cess_rate * 100, 1),
        "cess": round(cess, 2),
        "total_tax": round(total_tax, 2),
        "monthly_tax": round(total_tax / 12.0, 2),
        "effective_tax_rate": effective_tax_rate,
        "marginal_rate_pct": marginal_rate_pct,
        "take_home_annual": round(max(0.0, gross_total_unadjusted - total_tax), 2),
        "take_home_monthly": round(max(0.0, (gross_total_unadjusted - total_tax) / 12.0), 2),
    }


def _find_breakeven_extra_deduction(
    fy_rules: dict[str, Any],
    age: int,
    residential_status: str,
    employment_type: str,
    city: str,
    income: dict[str, Any],
    deductions: dict[str, Any],
    new_tax: float,
    old_tax: float,
) -> float | None:
    """Estimate additional Old-regime deductions needed so Old Regime tax <= New Regime tax."""
    if old_tax <= new_tax:
        return 0.0
    # Binary search on extra `other_chapter_via_old`
    lo, hi = 0.0, 2_500_000.0
    test_ded = dict(deductions)
    base_extra = float(deductions.get("other_chapter_via_old", 0.0))
    test_ded["other_chapter_via_old"] = base_extra + hi
    hi_res = _compute_single_regime(
        regime_key="old",
        fy_rules=fy_rules,
        age=age,
        residential_status=residential_status,
        employment_type=employment_type,
        city=city,
        income=income,
        deductions=test_ded,
    )
    if hi_res["total_tax"] > new_tax:
        return None
    for _ in range(32):
        mid = (lo + hi) / 2.0
        test_ded["other_chapter_via_old"] = base_extra + mid
        mid_res = _compute_single_regime(
            regime_key="old",
            fy_rules=fy_rules,
            age=age,
            residential_status=residential_status,
            employment_type=employment_type,
            city=city,
            income=income,
            deductions=test_ded,
        )
        if mid_res["total_tax"] <= new_tax:
            hi = mid
        else:
            lo = mid
    return round(hi / 100.0) * 100


def build_recommendations(
    fy_rules: dict[str, Any],
    age: int,
    residential_status: str,
    employment_type: str,
    city: str,
    income: dict[str, Any],
    deductions: dict[str, Any],
    old_res: dict[str, Any],
    new_res: dict[str, Any],
) -> list[dict[str, Any]]:
    caps = fy_rules["deduction_caps"]
    is_salaried = employment_type in {"salaried_private", "salaried_govt", "pensioner"}
    is_senior = age >= 60
    is_resident = residential_status == "resident"
    basic = float(income.get("basic_salary", 0.0))
    da = float(income.get("dearness_allowance", 0.0))
    annual_salary = float(income.get("annual_salary", 0.0))
    salary_base = (basic + da) if (basic + da) > 0 else (annual_salary * 0.50)

    def marginal_tax_saving(regime_res: dict[str, Any], extra_ded: float) -> float:
        rate = float(regime_res["marginal_rate_pct"]) / 100.0
        return round(extra_ded * rate * (1.0 + float(fy_rules["cess_rate"])), 0)

    recs: list[dict[str, Any]] = []

    # 1. Section 80CCD(2) — works in BOTH regimes!
    if is_salaried and salary_base > 0:
        max_nps_new = round(salary_base * float(caps["sec_80ccd_2_new_pct"]), 0)
        used_nps = float(income.get("employer_nps", 0.0))
        gap_nps = max(0.0, max_nps_new - used_nps)
        if gap_nps >= 5000 and new_res["total_tax"] > 0:
            est_save = marginal_tax_saving(new_res, gap_nps)
            recs.append(
                {
                    "id": "rec_80ccd2",
                    "section": "Section 80CCD(2)",
                    "title": "Employer NPS Contribution (Works in BOTH Regimes)",
                    "regime_applicability": "both",
                    "priority": "high" if est_save >= 15000 else "medium",
                    "current_used": round(used_nps, 0),
                    "max_limit": round(max_nps_new, 0),
                    "remaining_room": round(gap_nps, 0),
                    "estimated_tax_saving": est_save,
                    "action": f"Ask HR to restructure up to ₹{int(gap_nps):,} as employer NPS Tier-I contribution (up to 14% of Basic+DA in New Regime).",
                    "eligibility": "Salaried employees (private & govt). Combined employer EPF+NPS capped at ₹7.5L/year.",
                }
            )

    # 2. Section 80C (Old Regime)
    used_80c = (
        float(deductions.get("sec_80c_epf_ppf", 0.0))
        + float(deductions.get("sec_80c_elss", 0.0))
        + float(deductions.get("sec_80c_lic", 0.0))
        + float(deductions.get("sec_80c_home_principal", 0.0))
        + float(deductions.get("sec_80c_others", 0.0))
    )
    cap_80c = float(caps["sec_80c"])
    gap_80c = max(0.0, cap_80c - used_80c)
    if gap_80c > 0:
        recs.append(
            {
                "id": "rec_80c",
                "section": "Section 80C",
                "title": "Maximize 80C Investments (PPF, ELSS, EPF, Term LIC)",
                "regime_applicability": "old_only",
                "priority": "high" if old_res["total_tax"] > 0 and gap_80c >= 50000 else "medium",
                "current_used": round(min(used_80c, cap_80c), 0),
                "max_limit": round(cap_80c, 0),
                "remaining_room": round(gap_80c, 0),
                "estimated_tax_saving": marginal_tax_saving(old_res, gap_80c),
                "action": f"Invest up to ₹{int(gap_80c):,} in ELSS (3-yr lock-in), PPF, NPS Tier-I, Sukanya Samriddhi, or 5-yr Tax Saver FD.",
                "eligibility": "Available only under the Old Tax Regime. Overall cap ₹1,50,000.",
            }
        )

    # 3. Section 80CCD(1B) (Old Regime)
    used_1b = float(deductions.get("sec_80ccd_1b_nps", 0.0))
    cap_1b = float(caps["sec_80ccd_1b"])
    gap_1b = max(0.0, cap_1b - used_1b)
    if gap_1b > 0:
        recs.append(
            {
                "id": "rec_80ccd1b",
                "section": "Section 80CCD(1B)",
                "title": "Additional Self NPS Contribution",
                "regime_applicability": "old_only",
                "priority": "medium",
                "current_used": round(min(used_1b, cap_1b), 0),
                "max_limit": round(cap_1b, 0),
                "remaining_room": round(gap_1b, 0),
                "estimated_tax_saving": marginal_tax_saving(old_res, gap_1b),
                "action": f"Contribute ₹{int(gap_1b):,} to NPS Tier-I over and above Section 80C.",
                "eligibility": "Old Tax Regime only. Resident & eligible NPS subscribers aged 18–70.",
            }
        )

    # 4. Section 80D Health Insurance (Old Regime)
    self_cap = float(caps["sec_80d_self_senior"] if (deductions.get("sec_80d_self_senior") or is_senior) else caps["sec_80d_self_below_60"])
    parents_cap = float(caps["sec_80d_parents_senior"] if deductions.get("sec_80d_parents_senior") else caps["sec_80d_parents_below_60"])
    used_80d = (
        float(deductions.get("sec_80d_self_family", 0.0))
        + float(deductions.get("sec_80d_parents", 0.0))
        + min(float(deductions.get("sec_80d_preventive", 0.0)), float(caps["sec_80d_preventive"]))
    )
    total_80d_cap = self_cap + parents_cap
    gap_80d = max(0.0, total_80d_cap - used_80d)
    if gap_80d > 0:
        recs.append(
            {
                "id": "rec_80d",
                "section": "Section 80D",
                "title": "Health Insurance for Family & Parents",
                "regime_applicability": "old_only",
                "priority": "high" if gap_80d >= 25000 else "low",
                "current_used": round(min(used_80d, total_80d_cap), 0),
                "max_limit": round(total_80d_cap, 0),
                "remaining_room": round(gap_80d, 0),
                "estimated_tax_saving": marginal_tax_saving(old_res, gap_80d),
                "action": f"Claim up to ₹{int(gap_80d):,} via medical insurance premiums (self/family & parents) plus ₹5,000 preventive check-up.",
                "eligibility": "Old Tax Regime only. Non-cash payment required for insurance premiums.",
            }
        )

    # 5. Section 24(b) Home Loan Interest
    hl_self = float(income.get("home_loan_interest_self_occupied", 0.0))
    cap_24b = float(caps["sec_24b_self_occupied"])
    if 0 < hl_self < cap_24b:
        gap_24b = cap_24b - hl_self
        recs.append(
            {
                "id": "rec_24b",
                "section": "Section 24(b)",
                "title": "Self-Occupied Home Loan Interest Room",
                "regime_applicability": "old_only",
                "priority": "medium",
                "current_used": round(hl_self, 0),
                "max_limit": round(cap_24b, 0),
                "remaining_room": round(gap_24b, 0),
                "estimated_tax_saving": marginal_tax_saving(old_res, gap_24b),
                "action": f"Ensure your interest certificate covers up to ₹{int(cap_24b):,} (remaining room: ₹{int(gap_24b):,}).",
                "eligibility": "Old Tax Regime only for self-occupied property.",
            }
        )

    # 6. HRA optimization check (especially metro city expansion in FY 2026-27!)
    hra_rec = float(income.get("hra_received", 0.0))
    rent_paid = float(income.get("rent_paid", 0.0))
    if is_salaried and hra_rec > 0 and rent_paid <= 0:
        recs.append(
            {
                "id": "rec_hra",
                "section": "Section 10(13A) / Rule 2A",
                "title": "Claim House Rent Allowance (HRA) if Paying Rent",
                "regime_applicability": "old_only",
                "priority": "medium",
                "current_used": 0,
                "max_limit": round(hra_rec, 0),
                "remaining_room": round(hra_rec, 0),
                "estimated_tax_saving": marginal_tax_saving(old_res, hra_rec * 0.6),
                "action": f"If you live in rented accommodation, enter annual rent paid to claim HRA exemption ({int(old_res['hra_details']['applied_pct'])}% metro cap applies in {city}).",
                "eligibility": f"Old Tax Regime only. Rent receipts & landlord PAN required if annual rent > ₹1L. {fy_rules['hra_note']}",
            }
        )

    # 7. Section 80E & 80G awareness
    if float(deductions.get("sec_80e_education_interest", 0.0)) > 0:
        amt = float(deductions["sec_80e_education_interest"])
        recs.append(
            {
                "id": "rec_80e_active",
                "section": "Section 80E",
                "title": "Education Loan Interest Deduction Active",
                "regime_applicability": "old_only",
                "priority": "low",
                "current_used": round(amt, 0),
                "max_limit": None,
                "remaining_room": None,
                "estimated_tax_saving": marginal_tax_saving(old_res, amt),
                "action": "Continue retaining your lender's annual interest certificate; no upper cap for up to 8 consecutive years.",
                "eligibility": "Old Tax Regime only. Higher education loan for self, spouse, or children.",
            }
        )

    # 8. Savings/FD interest 80TTA / 80TTB
    int_sav = float(income.get("interest_income_savings", 0.0))
    int_fd = float(income.get("interest_income_fd", 0.0))
    if is_senior and is_resident and (int_sav + int_fd) > 0:
        ttb_cap = float(caps["sec_80ttb"])
        recs.append(
            {
                "id": "rec_80ttb",
                "section": "Section 80TTB",
                "title": "Senior Citizen Deposit Interest Exemption Active",
                "regime_applicability": "old_only",
                "priority": "low",
                "current_used": round(min(int_sav + int_fd, ttb_cap), 0),
                "max_limit": round(ttb_cap, 0),
                "remaining_room": round(max(0.0, ttb_cap - (int_sav + int_fd)), 0),
                "estimated_tax_saving": marginal_tax_saving(old_res, min(int_sav + int_fd, ttb_cap)),
                "action": "Senior citizens can deduct up to ₹50,000 of savings & FD interest under the Old Regime.",
                "eligibility": "Resident senior citizens (60+) opting for Old Tax Regime.",
            }
        )

    # 9. Section 87A zero-tax proximity tip for New Regime
    rebate_limit = float(fy_rules["new_regime"]["rebate_87a"]["max_taxable_income"])
    if is_resident and 0 < new_res["taxable_income"] - rebate_limit <= 200_000 and is_salaried:
        excess = round(new_res["taxable_income"] - rebate_limit, 0)
        recs.insert(
            0,
            {
                "id": "rec_87a_cliff",
                "section": "Section 87A Rebate",
                "title": f"Just ₹{int(excess):,} Above Zero-Tax Threshold!",
                "regime_applicability": "both",
                "priority": "high",
                "current_used": round(new_res["taxable_income"], 0),
                "max_limit": round(rebate_limit, 0),
                "remaining_room": excess,
                "estimated_tax_saving": round(new_res["total_tax"], 0),
                "action": f"If you shift ₹{int(excess):,} into eligible Employer NPS u/s 80CCD(2), your New Regime taxable income drops to ₹{int(rebate_limit):,}, unlocking the full ₹{int(fy_rules['new_regime']['rebate_87a']['max_rebate']):,} rebate!",
                "eligibility": f"Resident individuals under New Regime for FY {fy_rules['financial_year']}.",
            },
        )

    # Sort: high priority first, then estimated tax saving desc
    priority_rank = {"high": 0, "medium": 1, "low": 2}
    recs.sort(key=lambda r: (priority_rank.get(r["priority"], 2), -(r["estimated_tax_saving"] or 0)))
    return recs


def calculate_tax_comparison(
    *,
    financial_year: str,
    age: int,
    residential_status: str,
    employment_type: str,
    city: str,
    income: dict[str, Any],
    deductions: dict[str, Any],
    selected_regime: str = "auto",
) -> dict[str, Any]:
    fy_rules = get_fy_rules(financial_year)

    old_res = _compute_single_regime(
        regime_key="old",
        fy_rules=fy_rules,
        age=age,
        residential_status=residential_status,
        employment_type=employment_type,
        city=city,
        income=income,
        deductions=deductions,
    )
    new_res = _compute_single_regime(
        regime_key="new",
        fy_rules=fy_rules,
        age=age,
        residential_status=residential_status,
        employment_type=employment_type,
        city=city,
        income=income,
        deductions=deductions,
    )

    diff = old_res["total_tax"] - new_res["total_tax"]
    if abs(diff) < 1:
        recommended = "new"
        savings = 0.0
        explanation = (
            f"Both regimes result in nearly identical tax (₹{int(new_res['total_tax']):,}). "
            "The New Tax Regime is recommended as the default simpler option with lower compliance paperwork."
        )
    elif diff > 0:
        recommended = "new"
        savings = round(diff, 0)
        explanation = (
            f"The New Tax Regime saves you ₹{int(savings):,}/year compared to the Old Regime "
            f"(₹{int(new_res['total_tax']):,} vs ₹{int(old_res['total_tax']):,}) because wider slabs, "
            f"a higher ₹{int(fy_rules['new_regime']['standard_deduction']):,} standard deduction, and "
            f"the Section 87A rebate (up to ₹{int(fy_rules['new_regime']['rebate_87a']['max_taxable_income']):,} taxable income) "
            "outweigh your currently claimed deductions."
        )
    else:
        recommended = "old"
        savings = round(abs(diff), 0)
        explanation = (
            f"The Old Tax Regime saves you ₹{int(savings):,}/year compared to the New Regime "
            f"(₹{int(old_res['total_tax']):,} vs ₹{int(new_res['total_tax']):,}) because your claimed "
            f"exemptions & deductions (₹{int(old_res['total_exemptions_and_deductions']):,}) substantially reduce your taxable income."
        )

    effective_selected = recommended if selected_regime == "auto" else selected_regime
    breakeven_extra = _find_breakeven_extra_deduction(
        fy_rules=fy_rules,
        age=age,
        residential_status=residential_status,
        employment_type=employment_type,
        city=city,
        income=income,
        deductions=deductions,
        new_tax=new_res["total_tax"],
        old_tax=old_res["total_tax"],
    )

    recommendations = build_recommendations(
        fy_rules=fy_rules,
        age=age,
        residential_status=residential_status,
        employment_type=employment_type,
        city=city,
        income=income,
        deductions=deductions,
        old_res=old_res,
        new_res=new_res,
    )

    # Income composition breakdown for charts
    income_breakdown = [
        {"name": "Salary & Allowances", "value": round(old_res["gross_salary"], 0)},
        {"name": "Business Income", "value": round(old_res["business_income"], 0)},
        {"name": "Rental Income", "value": round(float(income.get("rental_income", 0.0)), 0)},
        {"name": "Interest Income", "value": round(old_res["interest_income"], 0)},
        {"name": "Other Income", "value": round(old_res["other_income"], 0)},
    ]
    income_breakdown = [item for item in income_breakdown if item["value"] > 0]

    # Projection curve across income levels (for Regime Comparison interactive chart)
    comparison_curve = []
    base_old_ded = old_res["chapter_via_deductions"] + old_res["hra_exemption"] + old_res["sec_24b_benefit"] + old_res["professional_tax"]
    test_levels = [600000, 900000, 1200000, 1500000, 1800000, 2100000, 2500000, 3000000, 4000000, 5000000]
    std_new = float(fy_rules["new_regime"]["standard_deduction"])
    std_old = float(fy_rules["old_regime"]["standard_deduction"])
    age_cat = get_age_category(age)
    for lvl in test_levels:
        n_ti = max(0.0, lvl - std_new - float(income.get("employer_nps", 0.0)))
        o_ti = max(0.0, lvl - std_old - base_old_ded)
        nt, _ = compute_slab_tax(n_ti, fy_rules["new_regime"]["slabs"])
        ot, _ = compute_slab_tax(o_ti, fy_rules["old_regime"]["slabs_by_age"][age_cat])
        if residential_status == "resident":
            nr = fy_rules["new_regime"]["rebate_87a"]
            if n_ti <= nr["max_taxable_income"]:
                nt = max(0.0, nt - nr["max_rebate"])
            elif nr.get("marginal_relief"):
                nt = min(nt, n_ti - nr["max_taxable_income"])
            or_cfg = fy_rules["old_regime"]["rebate_87a"]
            if o_ti <= or_cfg["max_taxable_income"]:
                ot = max(0.0, ot - or_cfg["max_rebate"])
        comparison_curve.append(
            {
                "income_label": f"₹{int(lvl / 100000)}L",
                "income": lvl,
                "new_tax": round(nt * (1 + float(fy_rules["cess_rate"])), 0),
                "old_tax": round(ot * (1 + float(fy_rules["cess_rate"])), 0),
            }
        )

    return {
        "financial_year": fy_rules["financial_year"],
        "assessment_year": fy_rules["assessment_year"],
        "fy_label": fy_rules["label"],
        "governing_act": fy_rules["governing_act"],
        "hra_note": fy_rules["hra_note"],
        "age_category": age_cat,
        "selected_regime": effective_selected,
        "recommended_regime": recommended,
        "estimated_savings": savings,
        "explanation": explanation,
        "breakeven_extra_deduction_old": breakeven_extra,
        "old_regime": old_res,
        "new_regime": new_res,
        "income_breakdown": income_breakdown,
        "comparison_curve": comparison_curve,
        "recommendations": recommendations,
        "disclaimer": (
            "Estimates are based on the configured Indian income tax slabs and rules for informational planning. "
            "Special-rate incomes (e.g., capital gains u/s 111A/112/112A, virtual digital assets, lottery) are excluded. "
            "Please verify with a qualified Chartered Accountant or incometax.gov.in before filing your ITR."
        ),
    }
