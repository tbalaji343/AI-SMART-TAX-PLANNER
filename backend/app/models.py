from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    profile: Mapped["UserProfile"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    incomes: Mapped[list["IncomeDetail"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    deductions: Mapped[list["Deduction"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    calculations: Mapped[list["TaxCalculation"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    reports: Mapped[list["TaxReport"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    chat_messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    age: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    residential_status: Mapped[str] = mapped_column(String(40), default="resident", nullable=False)
    employment_type: Mapped[str] = mapped_column(String(40), default="salaried_private", nullable=False)
    city: Mapped[str] = mapped_column(String(80), default="Bengaluru", nullable=False)
    financial_year: Mapped[str] = mapped_column(String(16), default="2026-27", nullable=False)
    preferred_regime: Mapped[str] = mapped_column(String(16), default="auto", nullable=False)
    pan_masked: Mapped[str] = mapped_column(String(20), default="", nullable=False)
    phone: Mapped[str] = mapped_column(String(24), default="", nullable=False)
    theme: Mapped[str] = mapped_column(String(16), default="light", nullable=False)
    email_reminders: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    auto_save_calcs: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="profile")


class IncomeDetail(Base):
    __tablename__ = "income_details"
    __table_args__ = (UniqueConstraint("user_id", "financial_year", name="uq_income_user_fy"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    financial_year: Mapped[str] = mapped_column(String(16), default="2026-27", nullable=False)
    annual_salary: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    basic_salary: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    dearness_allowance: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    hra_received: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    rent_paid: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_metro: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    other_allowances: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    employer_nps: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    employer_epf: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    professional_tax: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    business_income: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    rental_income: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    municipal_taxes_paid: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    home_loan_interest_let_out: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    home_loan_interest_self_occupied: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    interest_income_savings: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    interest_income_fd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    other_income: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="incomes")


class Deduction(Base):
    __tablename__ = "deductions"
    __table_args__ = (UniqueConstraint("user_id", "financial_year", name="uq_deduction_user_fy"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    financial_year: Mapped[str] = mapped_column(String(16), default="2026-27", nullable=False)
    sec_80c_epf_ppf: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    sec_80c_elss: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    sec_80c_lic: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    sec_80c_home_principal: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    sec_80c_others: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    sec_80ccd_1b_nps: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    sec_80d_self_family: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    sec_80d_self_senior: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sec_80d_parents: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    sec_80d_parents_senior: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sec_80d_preventive: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    sec_80e_education_interest: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    sec_80g_100_no_limit: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    sec_80g_50_no_limit: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    sec_80g_100_with_limit: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    sec_80g_50_with_limit: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    other_chapter_via_old: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="deductions")


class TaxCalculation(Base):
    __tablename__ = "tax_calculations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    financial_year: Mapped[str] = mapped_column(String(16), nullable=False)
    assessment_year: Mapped[str] = mapped_column(String(16), nullable=False)
    regime_selected: Mapped[str] = mapped_column(String(16), nullable=False)
    gross_total_income: Mapped[float] = mapped_column(Float, nullable=False)
    old_taxable_income: Mapped[float] = mapped_column(Float, nullable=False)
    old_total_tax: Mapped[float] = mapped_column(Float, nullable=False)
    new_taxable_income: Mapped[float] = mapped_column(Float, nullable=False)
    new_total_tax: Mapped[float] = mapped_column(Float, nullable=False)
    recommended_regime: Mapped[str] = mapped_column(String(16), nullable=False)
    estimated_savings: Mapped[float] = mapped_column(Float, nullable=False)
    result_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="calculations")
    reports: Mapped[list["TaxReport"]] = relationship(back_populates="calculation")


class TaxReport(Base):
    __tablename__ = "tax_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    calculation_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("tax_calculations.id", ondelete="SET NULL"), nullable=True
    )
    financial_year: Mapped[str] = mapped_column(String(16), nullable=False)
    assessment_year: Mapped[str] = mapped_column(String(16), nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    summary_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="reports")
    calculation: Mapped["TaxCalculation | None"] = relationship(back_populates="reports")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)  # "user" or "assistant"
    content: Mapped[str] = mapped_column(Text, nullable=False)
    provider: Mapped[str] = mapped_column(String(24), default="builtin", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="chat_messages")
