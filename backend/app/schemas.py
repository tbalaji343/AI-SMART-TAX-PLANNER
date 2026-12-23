from __future__ import annotations

import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
VALID_FYS = {"2024-25", "2025-26", "2026-27"}
VALID_RESIDENTIAL = {"resident", "non_resident", "rnor"}
VALID_EMPLOYMENT = {"salaried_private", "salaried_govt", "self_employed", "pensioner"}
VALID_REGIME_PREF = {"auto", "new", "old"}
VALID_THEMES = {"light", "dark"}


# ---------- Auth ----------

class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    city: str = Field(default="Bengaluru", max_length=80)
    employment_type: str = Field(default="salaried_private")

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if not EMAIL_REGEX.match(cleaned):
            raise ValueError("Please enter a valid email address.")
        return cleaned

    @field_validator("full_name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        cleaned = " ".join(v.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters.")
        return cleaned

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one letter and one number.")
        return v

    @field_validator("employment_type")
    @classmethod
    def validate_emp(cls, v: str) -> str:
        if v not in VALID_EMPLOYMENT:
            return "salaried_private"
        return v


class LoginRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=1)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class UserSummary(BaseModel):
    id: int
    full_name: str
    email: str
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserSummary


# ---------- Profile ----------

class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    age: int = Field(default=30, ge=18, le=110)
    residential_status: str = Field(default="resident")
    employment_type: str = Field(default="salaried_private")
    city: str = Field(default="Bengaluru", min_length=1, max_length=80)
    financial_year: str = Field(default="2026-27")
    preferred_regime: str = Field(default="auto")
    pan_masked: str = Field(default="", max_length=20)
    phone: str = Field(default="", max_length=24)
    theme: str = Field(default="light")
    email_reminders: bool = True
    auto_save_calcs: bool = True

    @field_validator("residential_status")
    @classmethod
    def val_res(cls, v: str) -> str:
        if v not in VALID_RESIDENTIAL:
            raise ValueError("Invalid residential status.")
        return v

    @field_validator("employment_type")
    @classmethod
    def val_emp(cls, v: str) -> str:
        if v not in VALID_EMPLOYMENT:
            raise ValueError("Invalid employment type.")
        return v

    @field_validator("financial_year")
    @classmethod
    def val_fy(cls, v: str) -> str:
        if v not in VALID_FYS:
            raise ValueError(f"Unsupported financial year. Choose from {sorted(VALID_FYS)}.")
        return v

    @field_validator("preferred_regime")
    @classmethod
    def val_reg(cls, v: str) -> str:
        if v not in VALID_REGIME_PREF:
            raise ValueError("Preferred regime must be auto, new, or old.")
        return v

    @field_validator("theme")
    @classmethod
    def val_theme(cls, v: str) -> str:
        if v not in VALID_THEMES:
            return "light"
        return v

    @field_validator("pan_masked")
    @classmethod
    def mask_pan_input(cls, v: str) -> str:
        cleaned = v.strip().upper()
        if not cleaned:
            return ""
        # Never store full unmasked PAN; keep only last 4 chars masked
        if len(cleaned) == 10 and cleaned[:5].isalpha() and cleaned[5:9].isdigit() and cleaned[9].isalpha():
            return f"XXXXXX{cleaned[-4:]}"
        if len(cleaned) > 10:
            return f"XXXXXX{cleaned[-4:]}"
        return cleaned


class ProfileResponse(BaseModel):
    full_name: str
    email: str
    age: int
    residential_status: str
    employment_type: str
    city: str
    financial_year: str
    preferred_regime: str
    pan_masked: str
    phone: str
    theme: str
    email_reminders: bool
    auto_save_calcs: bool
    updated_at: datetime


# ---------- Tax Inputs ----------

class IncomeInput(BaseModel):
    annual_salary: float = Field(default=0.0, ge=0, le=500_000_000)
    basic_salary: float = Field(default=0.0, ge=0, le=500_000_000)
    dearness_allowance: float = Field(default=0.0, ge=0, le=500_000_000)
    hra_received: float = Field(default=0.0, ge=0, le=100_000_000)
    rent_paid: float = Field(default=0.0, ge=0, le=100_000_000)
    is_metro: bool = True
    other_allowances: float = Field(default=0.0, ge=0, le=100_000_000)
    employer_nps: float = Field(default=0.0, ge=0, le=20_000_000)
    employer_epf: float = Field(default=0.0, ge=0, le=20_000_000)
    professional_tax: float = Field(default=0.0, ge=0, le=20_000)
    business_income: float = Field(default=0.0, ge=0, le=500_000_000)
    rental_income: float = Field(default=0.0, ge=0, le=200_000_000)
    municipal_taxes_paid: float = Field(default=0.0, ge=0, le=50_000_000)
    home_loan_interest_let_out: float = Field(default=0.0, ge=0, le=50_000_000)
    home_loan_interest_self_occupied: float = Field(default=0.0, ge=0, le=20_000_000)
    interest_income_savings: float = Field(default=0.0, ge=0, le=50_000_000)
    interest_income_fd: float = Field(default=0.0, ge=0, le=100_000_000)
    other_income: float = Field(default=0.0, ge=0, le=500_000_000)


class DeductionInput(BaseModel):
    sec_80c_epf_ppf: float = Field(default=0.0, ge=0, le=5_000_000)
    sec_80c_elss: float = Field(default=0.0, ge=0, le=5_000_000)
    sec_80c_lic: float = Field(default=0.0, ge=0, le=5_000_000)
    sec_80c_home_principal: float = Field(default=0.0, ge=0, le=5_000_000)
    sec_80c_others: float = Field(default=0.0, ge=0, le=5_000_000)
    sec_80ccd_1b_nps: float = Field(default=0.0, ge=0, le=5_000_000)
    sec_80d_self_family: float = Field(default=0.0, ge=0, le=1_000_000)
    sec_80d_self_senior: bool = False
    sec_80d_parents: float = Field(default=0.0, ge=0, le=1_000_000)
    sec_80d_parents_senior: bool = False
    sec_80d_preventive: float = Field(default=0.0, ge=0, le=100_000)
    sec_80e_education_interest: float = Field(default=0.0, ge=0, le=5_000_000)
    sec_80g_100_no_limit: float = Field(default=0.0, ge=0, le=50_000_000)
    sec_80g_50_no_limit: float = Field(default=0.0, ge=0, le=50_000_000)
    sec_80g_100_with_limit: float = Field(default=0.0, ge=0, le=50_000_000)
    sec_80g_50_with_limit: float = Field(default=0.0, ge=0, le=50_000_000)
    other_chapter_via_old: float = Field(default=0.0, ge=0, le=5_000_000)


class TaxCalculateRequest(BaseModel):
    financial_year: str = Field(default="2026-27")
    age: int = Field(default=30, ge=18, le=110)
    residential_status: str = Field(default="resident")
    employment_type: str = Field(default="salaried_private")
    city: str = Field(default="Bengaluru", max_length=80)
    income: IncomeInput
    deductions: DeductionInput
    selected_regime: Literal["auto", "new", "old"] = "auto"
    save_to_history: bool = True
    save_inputs: bool = True

    @field_validator("financial_year")
    @classmethod
    def check_fy(cls, v: str) -> str:
        if v not in VALID_FYS:
            raise ValueError(f"Unsupported financial year. Choose from {sorted(VALID_FYS)}.")
        return v


class TaxDataSaveRequest(BaseModel):
    financial_year: str = Field(default="2026-27")
    income: IncomeInput
    deductions: DeductionInput

    @field_validator("financial_year")
    @classmethod
    def check_fy(cls, v: str) -> str:
        if v not in VALID_FYS:
            raise ValueError(f"Unsupported financial year. Choose from {sorted(VALID_FYS)}.")
        return v


# ---------- Reports ----------

class ReportGenerateRequest(BaseModel):
    financial_year: str | None = None
    title: str | None = Field(default=None, max_length=180)


# ---------- Assistant ----------

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    financial_year: str | None = None

    @field_validator("message")
    @classmethod
    def strip_msg(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Please enter a question.")
        return cleaned
